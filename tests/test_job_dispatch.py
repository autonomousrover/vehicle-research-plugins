import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'plugins/research-workflow/scripts/job_dispatch.py'


def load_module():
    spec = importlib.util.spec_from_file_location('job_dispatch', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DispatcherTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.assertTrue(SCRIPT.exists(), 'resource-aware launcher is missing')
        self.m = load_module()
        self.policy = self.m.load_policy()
        self.policy.update(min_free_disk_gib=0.001, min_available_memory_mib=1,
                           memory_limit_mib=64, scratch_limit_mib=1,
                           timeout_seconds=2, poll_seconds=0.05, output_limit_mib=0.01)
        self.snapshot = dict(disk_free_bytes=10**10, memory_available_bytes=10**10,
                             memory_total_bytes=16*1024**3, memory_source='test-only',
                             memory_is_estimate=False, memory_pressure='normal', errors=[])
        self.state = self.root / 'state'

    def runner(self, job, code, policy=None):
        with mock.patch.object(self.m, 'telemetry', return_value=self.snapshot), \
             mock.patch.object(self.m, 'group_rss_bytes', return_value=1):
            return self.m.run_job(self.root, self.state, policy or self.policy,
                                  job, [sys.executable, '-c', code])

    def test_group_rss_sums_group_members_and_excludes_other_jobs(self):
        rows = ' 321 1024\n 321 2048\n 999 900000\n 321 512\n'
        with mock.patch.object(self.m, '_capture', return_value=rows):
            self.assertEqual(self.m.group_rss_bytes(321), (1024 + 2048 + 512) * 1024)
            self.assertEqual(self.m.group_rss_bytes(777), 0)

    def test_group_rss_propagates_observation_failure(self):
        with mock.patch.object(self.m, '_capture', side_effect=PermissionError('ps denied')):
            with self.assertRaises(PermissionError):
                self.m.group_rss_bytes(321)

    def test_missing_or_low_capacity_denies_without_launch(self):
        marker = self.root / 'launched'
        for index, (field, value) in enumerate([('disk_free_bytes', 0), ('memory_available_bytes', 0),
                             ('memory_available_bytes', None), ('memory_pressure', 'critical')]):
            with self.subTest(field=field, value=value):
                snapshot = dict(self.snapshot); snapshot[field] = value
                with mock.patch.object(self.m, 'telemetry', return_value=snapshot):
                    result = self.m.run_job(self.root, self.state, self.policy,
                                           'denied-'+str(index), [sys.executable, '-c',
                                           f'from pathlib import Path;Path({str(marker)!r}).touch()'])
                self.assertEqual(result['status'], 'denied')
                self.assertFalse(marker.exists())

    def test_policy_rejects_nonfinite_negative_unknown_and_unbounded_values(self):
        for key, value in [('memory_limit_mib', -1), ('timeout_seconds', float('nan')),
                           ('max_concurrent_jobs', 1000000), ('poll_seconds', 0),
                           ('unknown', 1), ('timeout_seconds', True)]:
            p = self.root / 'invalid.json'; p.write_text(json.dumps({key:value}))
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.m.load_policy(p)

    def test_success_and_failure_have_durable_checkpoints_and_cleanup(self):
        for job, code, status, exitcode in [('ok','print("hello")','succeeded',0),
                                           ('bad','raise SystemExit(7)','failed',7)]:
            result = self.runner(job, code)
            self.assertEqual(result['status'],status)
            self.assertEqual(result['exit_code'],exitcode)
            saved = json.loads(Path(result['checkpoint']).read_text())
            self.assertEqual(saved['status'],status)
            self.assertFalse(Path(saved['scratch_path']).exists())
            self.assertEqual(self.m.inspect_jobs(self.state), [])
        self.assertIn('hello',(self.state/'jobs/ok/output.log').read_text())

    def test_timeout_and_output_and_scratch_budgets(self):
        cases = [('timeout','import time;time.sleep(5)',{'timeout_seconds':0.1},'timeout'),
                 ('output','print("x"*100000)',{},'output_limit'),
                 ('scratch','import os;from pathlib import Path;Path(os.environ["TMPDIR"],"big").write_bytes(b"x"*2000000);import time;time.sleep(1)',{},'scratch_limit')]
        for job, code, overrides, reason in cases:
            with self.subTest(job=job):
                policy=dict(self.policy);policy.update(overrides)
                result=self.runner(job,code,policy)
                self.assertEqual(result['reason'],reason)
                self.assertEqual(result['status'],'terminated')
                self.assertLessEqual((self.state/f'jobs/{job}/output.log').stat().st_size,
                                     int(policy['output_limit_mib']*1024**2))
                self.assertEqual(self.m.inspect_jobs(self.state),[])

    def test_runtime_telemetry_loss_and_memory_limit(self):
        with mock.patch.object(self.m,'telemetry',side_effect=[self.snapshot,self.snapshot,
                        dict(self.snapshot,memory_available_bytes=None)]), \
             mock.patch.object(self.m,'group_rss_bytes',return_value=1):
            result=self.m.run_job(self.root,self.state,self.policy,'lost',[sys.executable,'-c','import time;time.sleep(2)'])
        self.assertEqual(result['reason'],'capacity_lost')
        with mock.patch.object(self.m,'telemetry',return_value=self.snapshot), \
             mock.patch.object(self.m,'group_rss_bytes',return_value=100*1024**2):
            result=self.m.run_job(self.root,self.state,self.policy,'rss',[sys.executable,'-c','import time;time.sleep(2)'])
        self.assertEqual(result['reason'],'memory_limit')

    def test_live_old_heartbeat_holds_slot_but_dead_owner_does_not(self):
        with self.m.reservation(self.state,self.root,self.policy,'live',self.snapshot) as lease:
            record=json.loads((self.state/'active.json').read_text())
            record['live']['heartbeat_at']=0
            (self.state/'active.json').write_text(json.dumps(record))
            with self.assertRaises(self.m.AdmissionDenied):
                with self.m.reservation(self.state,self.root,self.policy,'second',self.snapshot):pass
        self.assertEqual(self.m.inspect_jobs(self.state),[])
        with self.m.reservation(self.state,self.root,self.policy,'dead',self.snapshot):
            record=json.loads((self.state/'active.json').read_text())
            record['dead']['owner_pid']=999999999
            (self.state/'active.json').write_text(json.dumps(record))
            with self.m.reservation(self.state,self.root,self.policy,'replacement',self.snapshot):pass

    def test_racing_admission_has_one_winner(self):
        barrier=threading.Barrier(2);release=threading.Event();winners=[];losers=[]
        def contender(name):
            barrier.wait()
            try:
                with self.m.reservation(self.state,self.root,self.policy,name,self.snapshot):
                    winners.append(name);release.wait(1)
            except self.m.AdmissionDenied:losers.append(name);release.set()
        threads=[threading.Thread(target=contender,args=(str(i),))for i in range(2)]
        for t in threads:t.start()
        for t in threads:t.join(2)
        self.assertEqual(len(winners),1);self.assertEqual(len(losers),1)

    def test_reserved_budgets_are_subtracted_from_available_capacity(self):
        policy=dict(self.policy,max_concurrent_jobs=2)
        snapshot=dict(self.snapshot,memory_available_bytes=100*1024**2)
        with self.m.reservation(self.state,self.root,policy,'first',snapshot):
            with self.assertRaises(self.m.AdmissionDenied):
                with self.m.reservation(self.state,self.root,policy,'second',snapshot):pass

    def test_unsafe_ids_and_state_symlinks_are_rejected(self):
        for job in ['../escape','a/b','', 'x'*100]:
            with self.assertRaises(ValueError):self.runner(job,'pass')
        (self.root/'link').symlink_to(self.root,target_is_directory=True)
        with self.assertRaises(ValueError):self.m.inspect_jobs(self.root/'link')

    def test_platform_memory_parsers_label_estimates_and_unknown(self):
        with mock.patch.object(self.m.sys, 'platform', 'darwin'), \
             mock.patch.object(self.m, '_capture', side_effect=[
                 'System-wide memory free percentage: 50%', str(16*1024**3)]):
            result = self.m.telemetry(self.root)
        self.assertEqual(result['memory_available_bytes'], 8*1024**3)
        self.assertTrue(result['memory_is_estimate'])
        with mock.patch.object(self.m.sys, 'platform', 'darwin'), \
             mock.patch.object(self.m, '_capture', side_effect=PermissionError('denied')):
            result = self.m.telemetry(self.root)
        self.assertIsNone(result['memory_available_bytes'])
        self.assertEqual(result['memory_pressure'], 'unknown')
        with mock.patch.object(self.m.sys, 'platform', 'linux'), \
             mock.patch.object(Path, 'read_text', return_value='MemTotal: 16000 kB\nMemAvailable: 4000 kB\n'):
            result = self.m.telemetry(self.root)
        self.assertEqual(result['memory_available_bytes'], 4000*1024)
        self.assertFalse(result['memory_is_estimate'])

    def test_unknown_owner_liveness_and_orphan_child_keep_reservation(self):
        with self.m.reservation(self.state,self.root,self.policy,'owner',self.snapshot):
            with mock.patch.object(self.m,'_pid_alive',return_value=None):
                self.assertEqual(len(self.m.inspect_jobs(self.state)),1)
            record=json.loads((self.state/'active.json').read_text())
            record['owner'].update(owner_pid=999999999,process_group=123456)
            (self.state/'active.json').write_text(json.dumps(record))
            with mock.patch.object(self.m,'_group_alive',return_value=True):
                self.assertEqual(len(self.m.inspect_jobs(self.state)),1)
        # Test fixture cleanup: the synthetic group is not a real owned process.
        (self.state/'active.json').write_text('{}')

    def test_admission_is_shared_between_processes(self):
        ready=self.root/'ready'
        script = ("import importlib.util,time,pathlib; "
                  f"s=importlib.util.spec_from_file_location('jd',{str(SCRIPT)!r}); "
                  "m=importlib.util.module_from_spec(s);s.loader.exec_module(m); "
                  f"p={self.policy!r}; snap={self.snapshot!r}; "
                  f"lease=m.reservation(pathlib.Path({str(self.state)!r}),pathlib.Path({str(self.root)!r}),p,'child',snap); "
                  f"lease.__enter__();pathlib.Path({str(ready)!r}).touch();time.sleep(1);lease.__exit__(None,None,None)")
        child=subprocess.Popen([sys.executable,'-c',script],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            deadline=time.monotonic()+2
            while not ready.exists() and child.poll() is None and time.monotonic()<deadline:time.sleep(.01)
            self.assertTrue(ready.exists())
            with self.assertRaises(self.m.AdmissionDenied):
                with self.m.reservation(self.state,self.root,self.policy,'parent',self.snapshot):pass
            stdout,stderr=child.communicate(timeout=3)
            self.assertEqual(child.returncode,0,stderr.decode())
        finally:
            if child.poll() is None:child.kill()
            child.communicate()

    def test_normal_exit_and_timeout_cleanup_background_descendants(self):
        for job, timeout, parent_sleep in [('background',2,0),('background-timeout',.2,3)]:
            pidfile=self.root/(job+'.pid')
            code=("import subprocess,sys,time;from pathlib import Path;"
                  "p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(10)']);"
                  f"Path({str(pidfile)!r}).write_text(str(p.pid));time.sleep({parent_sleep})")
            policy=dict(self.policy,timeout_seconds=timeout)
            result=self.runner(job,code,policy)
            self.assertIn(result['status'],['succeeded','terminated'])
            pid=int(pidfile.read_text())
            probe=subprocess.run(['/bin/ps','-p',str(pid),'-o','state='],capture_output=True,text=True)
            self.assertTrue(not probe.stdout.strip() or probe.stdout.strip().startswith('Z'),probe.stdout)
            self.assertEqual(self.m.inspect_jobs(self.state),[])

    def test_sigterm_records_interrupted_and_releases_owned_resources(self):
        ready=self.root/'interrupt-ready'
        command=[sys.executable,'-c',f'from pathlib import Path;import time;Path({str(ready)!r}).touch();time.sleep(10)']
        driver=("import importlib.util,pathlib,json; "
                f"s=importlib.util.spec_from_file_location('jd',{str(SCRIPT)!r}); "
                "m=importlib.util.module_from_spec(s);s.loader.exec_module(m); "
                f"m.telemetry=lambda workspace:{self.snapshot!r};m.group_rss_bytes=lambda group:1; "
                f"print(json.dumps(m.run_job(pathlib.Path({str(self.root)!r}),pathlib.Path({str(self.state)!r}),{self.policy!r},'interrupt',{command!r})))")
        child=subprocess.Popen([sys.executable,'-c',driver],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            deadline=time.monotonic()+2
            while not ready.exists() and child.poll() is None and time.monotonic()<deadline:time.sleep(.01)
            self.assertTrue(ready.exists())
            child.send_signal(signal.SIGTERM)
            stdout,stderr=child.communicate(timeout=3)
            self.assertEqual(child.returncode,0,stderr)
            result=json.loads(stdout)
            self.assertEqual(result['status'],'interrupted')
            self.assertFalse(Path(result['scratch_path']).exists())
            self.assertEqual(self.m.inspect_jobs(self.state),[])
        finally:
            if child.poll() is None:child.kill()
            child.communicate()

    def test_missing_process_observation_denies_before_spawn(self):
        original=subprocess.Popen
        with mock.patch.object(self.m,'telemetry',return_value=self.snapshot), \
             mock.patch.object(self.m,'group_rss_bytes',side_effect=PermissionError('ps denied')), \
             mock.patch.object(self.m.subprocess,'Popen',wraps=original) as spawn:
            result=self.m.run_job(self.root,self.state,self.policy,'no-ps',[sys.executable,'-c','pass'])
        self.assertEqual(result['status'],'denied')
        spawn.assert_not_called()

    def test_state_filesystem_is_checked_separately_before_spawn(self):
        def disk(path):
            return mock.Mock(free=0 if self.state in [Path(path),*Path(path).parents] else 10**10)
        with mock.patch.object(self.m,'telemetry',return_value=self.snapshot), \
             mock.patch.object(self.m.shutil,'disk_usage',side_effect=disk), \
             mock.patch.object(self.m,'group_rss_bytes',return_value=1):
            result=self.m.run_job(self.root,self.state,self.policy,'state-full',[sys.executable,'-c','pass'])
        self.assertEqual(result['status'],'denied')
        self.assertIn('disk',result['reason'])

    def test_invalid_linux_memory_is_unknown(self):
        for raw in ['MemTotal: 0 kB\nMemAvailable: 1 kB\n',
                    'MemTotal: 1 kB\nMemAvailable: 2 kB\n']:
            with mock.patch.object(self.m.sys,'platform','linux'), \
                 mock.patch.object(Path,'read_text',return_value=raw):
                result=self.m.telemetry(self.root)
            self.assertIsNone(result['memory_available_bytes'])
            self.assertEqual(result['memory_pressure'],'unknown')

    def test_scratch_cleanup_failure_is_reported_and_releases_dead_group(self):
        with mock.patch.object(self.m.shutil,'rmtree',side_effect=PermissionError('cleanup denied')):
            result=self.runner('cleanup-denied','pass')
        self.assertEqual(result['status'],'failed')
        self.assertEqual(result['reason'],'scratch_cleanup_failed')
        self.assertEqual(self.m.inspect_jobs(self.state),[])
        saved=json.loads(Path(result['checkpoint']).read_text())
        self.assertEqual(saved['reason'],'scratch_cleanup_failed')

    def test_final_checkpoint_failure_still_releases_dead_group(self):
        original=self.m._atomic
        def write(path,value):
            if path.name=='checkpoint.json' and 'finished_at' in value:
                raise OSError('synthetic disk full')
            return original(path,value)
        with mock.patch.object(self.m,'_atomic',side_effect=write):
            result=self.runner('checkpoint-full','pass')
        self.assertEqual(result['status'],'failed')
        self.assertEqual(result['reason'],'checkpoint_write_failed')
        self.assertEqual(self.m.inspect_jobs(self.state),[])

    def test_cli_has_no_production_telemetry_override(self):
        p=subprocess.run([sys.executable,str(SCRIPT),'run','--help'],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertNotIn('--telemetry',p.stdout)
        self.assertIn('--job-id',p.stdout)


if __name__=='__main__':unittest.main()

#!/usr/bin/env bash
set -euo pipefail

# This entire script, including the image pull, runs under the host dispatcher.
# Docker adds a hard memory limit because daemon-owned container processes are
# outside the launcher's process group. Remove only this run's named container.
cad_image='python:3.11-bookworm@sha256:44a0a52367a650db49c0a09d2ecf3abf3940061538a3ec6ae456ba251bd3b149'
cad_container="cad-native-${GITHUB_RUN_ID:?}-${GITHUB_RUN_ATTEMPT:?}"
cleanup() { docker rm --force "$cad_container" >/dev/null 2>&1 || true; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
docker pull --quiet "$cad_image"
docker image inspect "$cad_image" --format '{{json .RepoDigests}}'
docker run --rm --name "$cad_container" --memory=2048m --cpus=2 --pids-limit=256 \
  --tmpfs /tmp:rw,size=536870912 \
  --mount "type=bind,source=$GITHUB_WORKSPACE,target=/workspace" --workdir /workspace \
  --env PYTHONDONTWRITEBYTECODE=1 --env OMP_NUM_THREADS=1 --env OPENBLAS_NUM_THREADS=1 \
  "$cad_image" bash .github/scripts/cad-native-checks.sh

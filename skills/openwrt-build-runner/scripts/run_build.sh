#!/usr/bin/env bash

set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  run_build.sh [options] [make-args...]

Options:
  --log-file PATH       Override the log file path. Default: ./compile.log
  --jobs N              Override the parallel job count. Default: host CPU count
  --fallback-jobs N     Override the fallback job count. Default: 1
  --no-fallback         Skip the single-threaded retry
  -h, --help            Show this help

Examples:
  run_build.sh
  run_build.sh package/chinadns-ng/clean package/chinadns-ng/compile
  run_build.sh --log-file tmp/openclash.log package/OpenClash/luci-app-openclash/compile
EOF
}

die() {
  echo "[ERROR] $*" >&2
  exit 1
}

cpu_count() {
  local count

  count="$(getconf _NPROCESSORS_ONLN 2>/dev/null || true)"
  if [[ -n "${count}" ]]; then
    printf '%s\n' "${count}"
    return 0
  fi

  count="$(nproc 2>/dev/null || true)"
  if [[ -n "${count}" ]]; then
    printf '%s\n' "${count}"
    return 0
  fi

  printf '1\n'
}

log_file="${LOG_FILE:-compile.log}"
jobs="${JOBS:-}"
fallback_jobs="${FALLBACK_JOBS:-1}"
use_fallback=1
make_args=()

while (($#)); do
  case "$1" in
    --log-file)
      [[ $# -ge 2 ]] || die "--log-file requires a path"
      log_file="$2"
      shift 2
      ;;
    --jobs)
      [[ $# -ge 2 ]] || die "--jobs requires a value"
      jobs="$2"
      shift 2
      ;;
    --fallback-jobs)
      [[ $# -ge 2 ]] || die "--fallback-jobs requires a value"
      fallback_jobs="$2"
      shift 2
      ;;
    --no-fallback)
      use_fallback=0
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      make_args+=("$@")
      break
      ;;
    *)
      make_args+=("$1")
      shift
      ;;
  esac
done

[[ -f Makefile && -f rules.mk ]] || die "Run this script from the OpenWrt repo root"

if [[ -z "${jobs}" ]]; then
  jobs="$(cpu_count)"
fi

mkdir -p "$(dirname "${log_file}")"
: > "${log_file}"

run_make() {
  local phase_label="$1"
  local phase_jobs="$2"
  shift 2
  local -a extra_args=("$@")
  local -a cmd=(make "-j${phase_jobs}")

  if ((${#make_args[@]})); then
    cmd+=("${make_args[@]}")
  fi

  if ((${#extra_args[@]})); then
    cmd+=("${extra_args[@]}")
  fi

  echo "[INFO] ${phase_label}"
  printf '[INFO] Command:'
  printf ' %q' "${cmd[@]}"
  printf '\n'

  set +e
  (
    set -o pipefail
    "${cmd[@]}" 2>&1 | tee -a "${log_file}"
  )
  local status=$?
  set -e
  return "${status}"
}

echo "[INFO] Log file: ${log_file}" | tee -a "${log_file}"
echo "[INFO] Parallel jobs: ${jobs}" | tee -a "${log_file}"

if run_make "Phase 1: parallel build" "${jobs}"; then
  echo "[INFO] Build completed without fallback" | tee -a "${log_file}"
  exit 0
fi

if (( use_fallback == 0 )); then
  echo "[ERROR] Parallel build failed and fallback is disabled" | tee -a "${log_file}"
  exit 1
fi

echo "[WARN] Parallel build failed; retrying with -j${fallback_jobs} V=s" | tee -a "${log_file}"

if run_make "Phase 2: fallback build" "${fallback_jobs}" V=s; then
  echo "[INFO] Fallback build completed successfully" | tee -a "${log_file}"
  exit 0
fi

echo "[ERROR] Fallback build failed; inspect ${log_file}" | tee -a "${log_file}"
exit 1

#!/bin/bash
# HidraSim job for the ICSC pod (workers-deployment-nodocker-*): inputs by condor file transfer, outputs copied
# directly to the run directory on storage_tmp (mounted on the pod as /mnt/endor/storage_tmp).
# Usage: icsc_job.sh <energy_GeV> <iE> <job> <nevents> <particle> <physlist> <outdir> [make_macro args...]
# Transferred inputs: DREMTubes, hidra_env.sh, make_macro.py (Geant4/ROOT from CVMFS).
set -e
# The pod image lacks the X11/GL/Motif/ICU system libraries DREMTubes links to: re-exec inside the ATLAS
# AlmaLinux 9 image from CVMFS (full el9 with HEP_OSlibs) via apptainer (unprivileged user namespaces).
IMG=${HIDRA_IMG:-/cvmfs/atlas.cern.ch/repo/containers/fs/singularity/x86_64-almalinux9}
if [ -z "$HIDRA_IN_CONTAINER" ] && ! /sbin/ldconfig -p 2>/dev/null | grep -q 'libGL.so.1 '; then
  echo "libGL.so.1 not on host: running in apptainer $IMG ($(apptainer --version 2>&1))"
  exec apptainer exec -B /cvmfs -B /mnt/endor -B "$PWD" --pwd "$PWD" --env HIDRA_IN_CONTAINER=1 "$IMG" /bin/bash "$0" "$@"
fi
EN=$1; IE=$2; JOB=$3; NEV=$4; PART=$5; PL=$6; OUT=$7
shift $(( $# < 7 ? $# : 7 )); MACARGS="$*"
[ -d "$OUT" ] || { echo "output directory $OUT not visible on $(hostname)"; exit 2; }
# the LCG view setup runs commands (e.g. R) that fail on the minimal pod image: do not abort on them
set +e; source ./hidra_env.sh; set -e
chmod +x DREMTubes
SEED=$((1000*IE + JOB + 1))
echo "missing libs:"; ldd ./DREMTubes | grep "not found" || echo "none"
python3 make_macro.py --energy "$EN" --nevents "$NEV" --seed "$SEED" --particle "$PART" $MACARGS > E${EN}_${JOB}.mac
T0=$(date +%s)
echo "host=$(hostname) E=$EN job=$JOB seed=$SEED particle=$PART start=$(date) cpu=$(lscpu | sed -n 's/^Model name: *//p') out=$OUT"
set +e
./DREMTubes -m E${EN}_${JOB}.mac -t 1 -pl "$PL" > E${EN}_${JOB}.run.log 2>&1
RC=$?
set -e
T1=$(date +%s)
tail -5 E${EN}_${JOB}.run.log
G4=$(grep -m1 -oE 'geant4-[0-9]+-[0-9]+(-patch-[0-9]+)?' E${EN}_${JOB}.run.log || true)
G4LIB=$(ldd ./DREMTubes | awk '/libG4run/{print $3}')
OS=$(grep PRETTY_NAME /etc/os-release | cut -d= -f2 | tr -d '"')
DATA=$(env | grep -E '^G4[A-Z]*DATA=' | sed -E 's#^([A-Z0-9]+)=.*/([^/]+)$#"\1":"\2"#' | paste -sd, -)
[ $RC -eq 0 ] && [ -f DREMTubesout_Run0.root ] && mv DREMTubesout_Run0.root sf_E${EN}_${JOB}.root
cat > E${EN}_${JOB}.json <<J
{"energy":"$EN","job":$JOB,"ie":$IE,"seed1":$SEED,"nev":$NEV,"particle":"$PART","physics_list":"$PL","macro_args":"$MACARGS",
 "host":"$(hostname)","os":"$OS","container":"${HIDRA_IN_CONTAINER:+$IMG}","start":$T0,"end":$T1,"elapsed_s":$((T1-T0)),"exit_code":$RC,
 "geant4":"$G4","geant4_lib":"$G4LIB","executable":"DREMTubes (transferred)","executable_md5":"$(md5sum DREMTubes | cut -d' ' -f1)",
 "env_file":"hidra_env.sh (transferred)","g4_datasets":{$DATA},"output_dir":"$OUT","condor_job":"${_CONDOR_JOB_AD:+$(awk -F' = ' '/^GlobalJobId/{gsub(/"/,"",$2);print $2}' "$_CONDOR_JOB_AD")}"}
J
# copy to storage (temporary name + rename, so that a partial file never looks complete)
put() { mkdir -p "$OUT/$2"; cp "$1" "$OUT/$2/.$1.part" && mv -f "$OUT/$2/.$1.part" "$OUT/$2/$1"; }
[ -f sf_E${EN}_${JOB}.root ] && put sf_E${EN}_${JOB}.root out
put E${EN}_${JOB}.json jobinfo; put E${EN}_${JOB}.mac macros; put E${EN}_${JOB}.run.log logs
# nothing goes back by condor file transfer
rm -f sf_E${EN}_${JOB}.root E${EN}_${JOB}.json E${EN}_${JOB}.mac E${EN}_${JOB}.run.log DREMTubesout_*.root
echo "end=$(date) elapsed_s=$((T1-T0)) nev=$NEV exit=$RC geant4=$G4 -> $OUT"
exit $RC

#!/bin/bash
# Register and submit a run on the ICSC pods with icsc.sub; jobs write directly to /storage_tmp/.../sim/<tag>/.
# Usage (proof-12): submit_icsc.sh <tag> <joblist> [note]   env: MACRO_ARGS, PARTICLE=e+, PHYSLIST=FTFP_BERT,
#   SRC=/mnt/proof-tn/home/turra/HidraSim (code of the executable), BUILD=$SRC/build, PRIO (condor priority)
# When the cluster is finished: condor/close_run.sh <tag> (from this checkout: merges out/*.root, copies condor logs).
set -e
TAG=$1; JOBLIST=$(readlink -f "$2"); NOTE=${3:-}
[ -n "$TAG" ] && [ -f "$JOBLIST" ] || { echo "usage: $0 <tag> <joblist> [note]"; exit 1; }
K=$(cd "$(dirname "$(readlink -f "$0")")" && pwd); TOOLS=$(dirname "$K")
SRC=${SRC:-/mnt/proof-tn/home/turra/HidraSim}; BUILD=${BUILD:-$SRC/build}
RUNS=/storage_tmp/atlas/turra/hidra/sim; PARTICLE=${PARTICLE:-e+}; PHYSLIST=${PHYSLIST:-FTFP_BERT}
[ -e "$RUNS/$TAG" ] && { echo "tag '$TAG' already exists"; exit 1; }
export HIDRA_DIR=$SRC HIDRA_RUNS=$RUNS HIDRA_EXE=$BUILD/DREMTubes
python3 $TOOLS/registry.py new "$TAG" "$JOBLIST" --note "$NOTE" --particle "$PARTICLE" --physlist "$PHYSLIST" --setup "$BUILD/hidra_env.sh" --macro-args "${MACRO_ARGS:-}"
mkdir -p $RUNS/$TAG/out $RUNS/$TAG/jobinfo $RUNS/$TAG/macros $RUNS/$TAG/logs /mnt/proof-tn/home/turra/HidraSim/runs/condorlogs/$TAG
# the pod jobs run as uid 1000 (slot1_1), not turra: the output subdirectories must be writable by others while
# the run is active; close_run.sh copies the files back to turra ownership and removes o+w.
chmod o+w $RUNS/$TAG/out $RUNS/$TAG/jobinfo $RUNS/$TAG/macros $RUNS/$TAG/logs
cd $K
OUT=$(condor_submit icsc.sub tag="$TAG" joblist="$RUNS/$TAG/joblist.txt" build="$BUILD" src="$SRC" particle="$PARTICLE" physlist="$PHYSLIST" macroargs="${MACRO_ARGS:-}" ${PRIO:+-append "priority = $PRIO"})
echo "$OUT"; CID=$(echo "$OUT" | sed -nE 's/.*submitted to cluster ([0-9]+).*/\1/p')
cp -p icsc.sub icsc_job.sh "$RUNS/$TAG/"
python3 $TOOLS/registry.py set "$TAG" cluster_id="$CID" status='"⚠ IN CORSO (non terminata)"' submitted="\"$(date -Iseconds)\""
echo "registered $TAG (cluster $CID)"

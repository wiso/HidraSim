#!/bin/bash
# Register and submit one tb26shape series on the ICSC pods (from proof-11/12).
# Usage: tb26shape/submit.sh <series> [note]    env: PRIO (condor priority)
# Close when finished: tb26shape/close_run.sh tb26shape_<series>, then slim.py (see README.md).
set -e
K=$(cd "$(dirname "$(readlink -f "$0")")" && pwd); SRC=$(dirname "$K")
S=$1; NOTE=${2:-}; TAG=tb26shape_$S
RUNS=/storage_tmp/atlas/turra/hidra/sim; D=$RUNS/$TAG
[ -e "$D" ] && { echo "tag $TAG already exists"; exit 1; }
TMP=$(mktemp -d); python3 $K/make_joblist.py "$S" --outdir $TMP
MA=$(python3 $K/make_joblist.py "$S" --outdir $TMP --print-args)
export HIDRA_DIR=$SRC HIDRA_RUNS=$RUNS HIDRA_EXE=$SRC/build/DREMTubes
python3 $K/registry.py new "$TAG" $TMP/joblist.txt --note "$NOTE" --particle e+ --physlist FTFP_BERT --setup "$SRC/build/hidra_env.sh" --macro-args "$MA"
cp $TMP/points.tsv "$D/"; rm -rf $TMP
mkdir -p $D/out $D/jobinfo $D/macros $D/logs /mnt/proof-tn/home/turra/HidraSim/runs/condorlogs/$TAG
chmod o+w $D/out $D/jobinfo $D/macros $D/logs     # pod jobs run as uid 1000; close_run.sh re-owns
cd $K
OUT=$(condor_submit icsc_shape.sub tag="$TAG" joblist="$D/joblist.txt" macroargs="$MA" ${PRIO:+-append "priority = $PRIO"})
echo "$OUT"; CID=$(echo "$OUT" | sed -nE 's/.*submitted to cluster ([0-9]+).*/\1/p')
cp -p icsc_shape.sub icsc_job.sh make_joblist.py slim.py "$D/"
python3 $K/registry.py set "$TAG" cluster_id="$CID" status='"⚠ IN CORSO (non terminata)"' submitted="\"$(date -Iseconds)\""
echo "registered $TAG (cluster $CID), macro args: $MA"

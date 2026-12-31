#!/bin/bash
# usage: cloudrun.sh check | deploy <region> <cpu> | bench <region> <plan> | clean <region>
# Private service, one instance at most, no idle instances. Run "check" and read the budget before "deploy".
set -e
P=${PROJECT:-reelmaker-spikes}; R=${2:-us-central1}; S=reelmaker-sp5; g() { gcloud --quiet --project "$P" "$@"; }
case $1 in
check) gcloud projects describe "$P" --format='value(projectId,lifecycleState)'; g billing projects describe "$P" --format='value(billingEnabled)'
  g services list --enabled --format='value(config.name)' | grep -E '^(run|cloudbuild|artifactregistry|billingbudgets)\.' || true;;
deploy) g services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
  g run deploy $S --source /w --region "$R" --cpu "${3:-4}" --memory 8Gi --concurrency 1 --min-instances 0 --max-instances 1 --timeout 400 --cpu-boost --execution-environment gen2 --no-allow-unauthenticated;;
bench) URL=$(g run services describe $S --region "$R" --format='value(status.url)'); T=$(gcloud auth print-identity-token)
  for k in ${3//,/ }; do case $k in wait*) sleep "${k#wait}";; *) curl -s -m 400 -H "Authorization: Bearer $T" -w ' wall_s=%{time_total}\n' "$URL/$k" | sed "s/^/RESULT cloudrun $R /";; esac; done;;
clean) g run services delete $S --region "$R"; g artifacts repositories delete cloud-run-source-deploy --location "$R";;
esac

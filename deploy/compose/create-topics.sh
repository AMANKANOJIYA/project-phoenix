#!/bin/sh
# Creates Phoenix topics (idempotent). Run inside the kafka container: make topics
set -eu
BIN=/opt/kafka/bin
BS=localhost:9092
for t in \
  submission.received \
  extraction.completed extraction.failed \
  erp.po.upserted erp.grn.upserted erp.refresh.requested erp.refresh.completed \
  agent.job.requested agent.report.completed \
  case.opened case.resolved \
  payment.instruction.events \
  submission.received.dlq extraction.completed.dlq agent.job.requested.dlq
do
  "$BIN/kafka-topics.sh" --bootstrap-server "$BS" --create --if-not-exists \
    --topic "$t" --partitions 3 --replication-factor 1 >/dev/null
  echo "topic ok: $t"
done

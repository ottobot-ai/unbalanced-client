# Post-move verification checklist

Use this after an Unbalanced run completes.

## Safety gates

- Confirm the operation is no longer active.
- Record final operation id, kind, dry-run flag, and finish time.
- Save a final read-only snapshot for later review.
- Review the most recent logs for transfer errors or stop events.

## Data movement checks

- Compare `bytesToTransfer` vs `bytesTransferred` / `deltaTransfer`.
- Inspect the history entry for the completed operation.
- Spot-check a sample of moved folders on destination disks.
- Confirm source folders were removed only if the operation intended a move.
- Re-run locate checks for important paths to confirm expected placement.

## Disk health / distribution checks

- Capture disk free-space before vs after.
- Confirm target disks still retain the configured reserve margin.
- Check that resulting distribution matches the goal of the move.
- Note any disks that should be excluded from future scheduling.

## Scheduler-oriented follow-up

- Classify result: success, partial success, failed, or aborted.
- Record observed throughput and ETA accuracy.
- Record any error signatures worth stall detection later.
- Update candidate rules for the next planning batch.

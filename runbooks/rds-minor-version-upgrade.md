# Upgrade the shared MySQL RDS instance (minor version)

Owner: Platform team. Applies to the shared MySQL RDS instance that hosts the application databases for non-production environments.

## Pre-checks

1. Raise a normal change ticket and get approval from the change advisory board. Production upgrades need a second approver.
2. Confirm the target version is available:
   `aws rds describe-db-engine-versions --engine mysql --engine-version <current> --query 'DBEngineVersions[].ValidUpgradeTarget[].EngineVersion'`
3. Take a manual snapshot:
   `aws rds create-db-snapshot --db-instance-identifier shared-mysql --db-snapshot-identifier pre-upgrade-<date>`
4. Tell the dependent teams; the upgrade causes 5 to 10 minutes of downtime on a Single-AZ instance.

## Steps

1. Apply the upgrade in the maintenance window:
   `aws rds modify-db-instance --db-instance-identifier shared-mysql --engine-version <target> --apply-immediately`
2. Watch the status until it is available:
   `aws rds wait db-instance-available --db-instance-identifier shared-mysql`
3. Run the smoke tests pipeline for each dependent service.

## Rollback

RDS cannot downgrade in place. Restore the pre-upgrade snapshot to a new instance and repoint the service connection strings. Expect about 30 minutes.

## Post-checks

Check error logs in CloudWatch for 24 hours. Close the change ticket.

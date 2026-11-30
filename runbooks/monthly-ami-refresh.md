# Monthly AMI refresh

Owner: Platform team. Every EC2 instance (build agents, author and publish servers in non-production) must run an AMI built in the last 35 days.

## Schedule

The `ami-build` Packer pipeline runs on the first Monday of each month. Roll out by the second Friday.

## Steps

1. Check the Packer pipeline run in Azure DevOps succeeded and note the new AMI id.
2. Check the vulnerability scan on the new AMI has no critical findings. If it has, stop and raise it with Security.
3. Update the AMI id in the Terraform variables file `envs/<env>/ami.auto.tfvars`.
4. Raise a pull request; the pipeline runs `terraform plan`. Review that only launch templates change.
5. Merge and approve the apply stage for test first, then the other environments.
6. Start an instance refresh for each auto scaling group:
   `aws autoscaling start-instance-refresh --auto-scaling-group-name <asg> --preferences MinHealthyPercentage=90`

## Rollback

Revert the tfvars change and apply. Start another instance refresh.

# Clean up stopped Azure DevOps build agents

Owner: Platform team. Applies to self-hosted Azure DevOps agents running on EC2 and on EKS.

## Symptoms

Pipelines queue for a long time with "No agent found in pool". The agent pool shows many agents as Offline. EC2 build agents in a stopped state still count against the pool limit.

## Diagnosis

1. List offline agents in the pool:
   `az pipelines agent list --pool-id <pool-id> --query "[?status=='offline'].{id:id,name:name}" -o table`
2. For EKS agents, check for pods stuck in Terminating:
   `kubectl get pods -n ado-agents | grep Terminating`
3. For EC2 agents, list stopped instances tagged as build agents:
   `aws ec2 describe-instances --filters Name=tag:role,Values=ado-agent Name=instance-state-name,Values=stopped`

## Steps

1. Remove offline agents from the pool. The scheduled clean-up pipeline `agent-cleanup` does this nightly; run it manually from Azure DevOps if the pool is blocked now.
2. Force-delete stuck EKS agent pods:
   `kubectl delete pod <pod> -n ado-agents --grace-period=0 --force`
3. Terminate stopped EC2 agents older than 24 hours. The auto scaling group replaces them from the latest agent AMI.
4. Re-queue the blocked pipelines.

## Prevention

Keep the nightly `agent-cleanup` pipeline enabled. Agents should be ephemeral: one job per agent on EKS.

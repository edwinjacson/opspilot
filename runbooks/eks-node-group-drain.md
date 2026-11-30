# Drain and replace an EKS node group

Owner: Platform team. Use when upgrading the node group AMI, changing instance type, or replacing an unhealthy node.

## Pre-checks

1. Check every deployment has a PodDisruptionBudget so draining does not take a service fully down:
   `kubectl get pdb -A`
2. Check the cluster has room for the pods from one node: `kubectl top nodes`.

## Steps

1. Cordon the node so no new pods are scheduled on it:
   `kubectl cordon <node>`
2. Drain it:
   `kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --timeout=10m`
3. If drain is blocked by a PodDisruptionBudget, wait and retry. Do not use `--disable-eviction` in production.
4. For a managed node group update, run:
   `aws eks update-nodegroup-version --cluster-name <cluster> --nodegroup-name <nodegroup>`
5. Check all pods are running again: `kubectl get pods -A | grep -v Running`

## Rollback

Uncordon the node with `kubectl uncordon <node>` if the replacement fails.

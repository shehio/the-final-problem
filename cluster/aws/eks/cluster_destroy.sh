#!/bin/bash
set -euo pipefail

CLUSTER=myapp-eks-cluster
REGION=us-east-1

# Kubernetes, not Terraform, creates the load balancers and EBS volumes. Remove them
# while the cluster is up: left behind they keep billing, and the load balancers
# stop Terraform from deleting the VPC.
exists=$(aws eks list-clusters --region "$REGION" --query "contains(clusters, '$CLUSTER')" --output text)
if [ "$exists" = "True" ]; then
    # A separate kubeconfig, so helm and kubectl can only touch this cluster.
    KUBECONFIG=$(mktemp)
    export KUBECONFIG
    aws eks update-kubeconfig --region "$REGION" --name "$CLUSTER"

    helm list --all-namespaces | awk 'NR > 1 {print $1, $2}' | while read -r release namespace; do
        helm uninstall "$release" --namespace "$namespace" --wait
    done
    # Both commands wait until Kubernetes has finished the cleanup.
    kubectl delete service --all-namespaces --field-selector spec.type=LoadBalancer
    kubectl delete pvc --all --all-namespaces

    for _ in $(seq 60); do
        volumes=$(kubectl get pv --output name)
        [ -n "$volumes" ] || break
        echo "Waiting for the EBS volumes to be deleted..."
        sleep 5
    done
    [ -z "$volumes" ] || { echo "Still there, delete them first: $volumes" >&2; exit 1; }
    rm -f "$KUBECONFIG"
fi

# Terraform asks for allowed_cidr even though destroy doesn't use it.
export TF_VAR_allowed_cidr="${ALLOWED_CIDR:-127.0.0.1/32}"
terraform destroy -auto-approve

# Allow only your own IP to reach the cluster's API endpoint (override with ALLOWED_CIDR).
ALLOWED_CIDR="${ALLOWED_CIDR:-$(curl -fsS https://checkip.amazonaws.com)/32}"
[ "$ALLOWED_CIDR" != "/32" ] || { echo "Could not detect your IP; set ALLOWED_CIDR." >&2; exit 1; }
export TF_VAR_allowed_cidr="$ALLOWED_CIDR"

terraform init
terraform plan
terraform apply -auto-approve
aws eks update-kubeconfig --name myapp-eks-cluster

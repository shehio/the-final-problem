helm repo add hashicorp https://helm.releases.hashicorp.com
# ACLs are off: allow only your own IP to reach the UI and mesh gateway load balancers (override with ALLOWED_CIDR).
ALLOWED_CIDR="${ALLOWED_CIDR:-$(curl -fsS https://checkip.amazonaws.com)/32}"
[ "$ALLOWED_CIDR" != "/32" ] || { echo "Could not detect your IP; set ALLOWED_CIDR." >&2; exit 1; }
values=$(mktemp)
sed "s|__ALLOWED_CIDR__|$ALLOWED_CIDR|" consul-values.yaml > "$values"
helm install consul-release hashicorp/consul --version 1.0.0 --values "$values" --set global.datacenter=eks
rm -f "$values"
kubectl get pods
kubectl get all

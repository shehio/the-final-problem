helm repo add strimzi https://strimzi.io/charts/

helm install kafka-app strimzi/strimzi-kafka-operator

# The external listener has no auth: allow only your own IP (override with ALLOWED_CIDR).
ALLOWED_CIDR="${ALLOWED_CIDR:-$(curl -fsS https://checkip.amazonaws.com)/32}"
[ "$ALLOWED_CIDR" != "/32" ] || { echo "Could not detect your IP; set ALLOWED_CIDR." >&2; exit 1; }

sed "s|__ALLOWED_CIDR__|$ALLOWED_CIDR|" kafka-values.yaml | kubectl apply -f -

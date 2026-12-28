# Bitnami moved its free versioned images to bitnamilegacy, which gets no more updates.
# The chart refuses other repositories unless allowInsecureImages is set.
helm install my-redis bitnami/redis --version 22.0.7 \
  --set image.repository=bitnamilegacy/redis --set global.security.allowInsecureImages=true

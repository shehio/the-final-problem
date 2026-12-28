# Bitnami moved its free versioned images to bitnamilegacy, which gets no more updates.
helm install my-cassandra bitnami/cassandra --version 11.3.4 --set image.repository=bitnamilegacy/cassandra

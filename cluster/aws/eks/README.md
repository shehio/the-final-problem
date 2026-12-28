Please fill in Access Key Id and Access Key Secret in `variables.tf` before you attempt running cloud provision script.
Run `./cluster_provision.sh` to provision the eks cluster.
Only your own IP can reach the cluster's API endpoint. If your IP changes, run the script again, or set `ALLOWED_CIDR` to a range that covers you.

Run `./cluster_destroy.sh` when you are done: the cluster, its nodes, and the NAT gateway bill by the hour. It removes every Helm release, load balancer, and volume in the cluster, then runs `terraform destroy`.

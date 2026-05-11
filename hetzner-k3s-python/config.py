import pulumi

cfg = pulumi.Config()

# Cloud region
region = "nbg1"  # nbg1 (Nuremberg), hel1 (Helsinki), ash (Ashburn)

# Network
network_cidr = "10.0.0.0/16"
subnet_cidr = "10.0.1.0/24"
master_private_ip = "10.0.1.1"

# Nodes
server_image = "ubuntu-24.04"
master_type = "cx23"
worker_type = "cx23"
worker_count = 2
k3s_version = "v1.32.4+k3s1"  # check https://github.com/k3s-io/k3s/releases for latest

# Secrets
ssh_public_key = cfg.require_secret("sshPublicKey")
k3s_token = cfg.require_secret("k3sToken")

# Your public IP for firewall rules — run: pulumi config set myIp "$(curl -s ifconfig.me)/32" --secret
my_ip = cfg.require_secret("myIp")

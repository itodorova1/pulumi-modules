# hetzner-k3s-python

Pulumi (Python) module that provisions a k3s Kubernetes cluster on Hetzner Cloud with private networking and a NAT gateway.

## Architecture

```
                            INTERNET
                                │
                    ┌───────────┴───────────┐
                    │    Hetzner Firewall    │
                    │  in:  80, 443 (all)   │
                    │  in:  22, 6443        │
                    │       (your IP only)  │
                    │  out: all             │
                    └───────────┬───────────┘
                                │
                                │ public IP (eth0)
                    ┌───────────┴───────────┐
                    │      k3s-master       │
                    │  eth0:   <public IP>  │
                    │  enp7s0: 10.0.1.1     │
                    │                       │
                    │  • k3s control plane  │
                    │  • NAT gateway        │◄── MASQUERADE for 10.0.1.0/24
                    └───────────┬───────────┘
                                │
          ══════════════════════╪════════════════════════
          Hetzner Private Network  10.0.0.0/16
          Private gateway: 10.0.0.1
          NetworkRoute:   0.0.0.0/0 → 10.0.1.1 (master)
          ══════════════════════╪════════════════════════
                                │
                    ┌───────────┴───────────┐
                    │      k3s-worker-N     │
                    │  enp7s0: 10.0.1.x     │
                    │  no public IP         │
                    │                       │
                    │  • k3s worker node    │
                    └───────────────────────┘

Inbound:  Internet → Firewall → Master (eth0) → Ingress → Services
Outbound: Worker → 10.0.0.1 → [NetworkRoute] → Master (NAT) → Internet
Cluster:  Master ↔ Workers via private network (10.0.0.1)
```

## Resources created

- Hetzner private network + subnet
- Hetzner firewall (HTTP/HTTPS open, SSH/k8s API restricted to your IP)
- SSH key
- 1 master node (public IP, k3s server, NAT gateway)
- N worker nodes (private IP only, k3s agent)
- Network route for worker internet access via master

## Prerequisites

- [Pulumi CLI](https://www.pulumi.com/docs/install/)
- [Python 3.8+](https://www.python.org/)
- Hetzner Cloud account and API token

## Setup

```bash
# Create and activate virtualenv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Initialise a new stack
pulumi stack init dev

# Generate a dedicated SSH key pair for node access
ssh-keygen -t ed25519 -f ~/.ssh/hetzner_k3s

# Set required secrets
pulumi config set hcloud:token YOUR_HETZNER_TOKEN --secret
pulumi config set sshPublicKey "$(cat ~/.ssh/hetzner_k3s.pub)" --secret
pulumi config set k3sToken "$(openssl rand -hex 32)" --secret
pulumi config set myIp "$(curl -s ifconfig.me)/32" --secret
```

## Configuration

| Key | Description | Default |
|---|---|---|
| `hcloud:token` | Hetzner Cloud API token | required |
| `sshPublicKey` | SSH public key for node access | required |
| `k3sToken` | k3s cluster join token | required |
| `myIp` | Your public IP for firewall rules | required |

Tunable values in [config.py](config.py):

| Variable | Description | Default |
|---|---|---|
| `region` | Hetzner datacenter | `nbg1` |
| `master_type` | Master server type | `cx23` |
| `worker_type` | Worker server type | `cx23` |
| `worker_count` | Number of worker nodes | `2` |
| `k3s_version` | k3s version to install | `v1.32.4+k3s1` |

## Deploy

```bash
pulumi preview   # dry run
pulumi up        # deploy
pulumi destroy   # tear down
```

After deploying, get the master IP and kubeconfig:

```bash
pulumi stack output master_ip
ssh -i ~/.ssh/id_ed25519 root@$(pulumi stack output master_ip) cat /etc/rancher/k3s/k3s.yaml
```

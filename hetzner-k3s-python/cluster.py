import pulumi
import pulumi_hcloud as hcloud
import config


def create_cluster(network, subnet, firewall):
    ssh_key = hcloud.SshKey(
        "k3s-ssh-key",
        name="k3s-ssh-key",
        public_key=config.ssh_public_key,
        labels={"env": "dev"},
    )

    master = hcloud.Server(
        "k3s-master",
        name="k3s-master",
        server_type=config.master_type,
        image=config.server_image,
        location=config.region,
        ssh_keys=[ssh_key.id],
        labels={"env": "dev", "role": "master"},
        networks=[
            hcloud.ServerNetworkArgs(
                network_id=network.id,
                ip=config.master_private_ip,
            )
        ],
        firewall_ids=[firewall.id],
        user_data=config.k3s_token.apply(
            lambda token: f"""#!/bin/bash
until IFACE=$(ip -o link show | awk '/mtu 1450/{{gsub(/:$/,"",$2); print $2}}') \
   && IP=$(ip -4 -o addr show "$IFACE" 2>/dev/null | awk '{{split($4,a,"/"); print a[1]}}') \
   && [ -n "$IP" ]; do sleep 2; done

echo net.ipv4.ip_forward=1 >> /etc/sysctl.conf && sysctl -p
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends iptables-persistent
iptables -t nat -A POSTROUTING -s {config.subnet_cidr} -o eth0 -j MASQUERADE
netfilter-persistent save

curl -sfL https://get.k3s.io | \
  INSTALL_K3S_VERSION="{config.k3s_version}" \
  K3S_TOKEN="{token}" \
  sh -s - server \
  --disable=traefik \
  --flannel-iface="$IFACE" \
  --node-ip="$IP" \
  --advertise-address="$IP"
"""
        ),
        opts=pulumi.ResourceOptions(depends_on=[subnet, firewall]),
    )

    # Created after master — gateway points to master's private IP
    nat_route = hcloud.NetworkRoute(
        "nat-route",
        network_id=network.id,
        destination="0.0.0.0/0",
        gateway=config.master_private_ip,
        opts=pulumi.ResourceOptions(
            parent=network,
            depends_on=[master],
        ),
    )

    workers = []
    for i in range(config.worker_count):
        worker = hcloud.Server(
            f"k3s-worker-{i}",
            name=f"k3s-worker-{i}",
            server_type=config.worker_type,
            image=config.server_image,
            location=config.region,
            ssh_keys=[ssh_key.id],
            labels={"env": "dev", "role": "worker"},
            networks=[
                hcloud.ServerNetworkArgs(
                    network_id=network.id,
                )
            ],
            public_nets=[hcloud.ServerPublicNetArgs(
                ipv4_enabled=False,
                ipv6_enabled=False,
            )],
            firewall_ids=[firewall.id],
            user_data=config.k3s_token.apply(
                lambda token: f"""#!/bin/bash
cat > /etc/netplan/60-private-gateway.yaml << 'NETPLAN'
network:
  version: 2
  ethernets:
    enp7s0:
      nameservers:
        addresses: [1.1.1.1, 8.8.8.8]
      routes:
        - to: 0.0.0.0/0
          via: 10.0.0.1
NETPLAN
chmod 600 /etc/netplan/60-private-gateway.yaml
netplan apply

until IFACE=$(ip -o link show | awk '/mtu 1450/{{gsub(/:$/,"",$2); print $2}}') \
   && IP=$(ip -4 -o addr show "$IFACE" 2>/dev/null | awk '{{split($4,a,"/"); print a[1]}}') \
   && [ -n "$IP" ]; do sleep 2; done
until curl -sk https://{config.master_private_ip}:6443/ping | grep -q pong; do sleep 5; done

curl -sfL https://get.k3s.io | \
  INSTALL_K3S_VERSION="{config.k3s_version}" \
  K3S_TOKEN="{token}" \
  K3S_URL="https://{config.master_private_ip}:6443" \
  sh -s - agent \
  --flannel-iface="$IFACE" \
  --node-ip="$IP"
"""
            ),
            opts=pulumi.ResourceOptions(depends_on=[master, nat_route]),
        )
        workers.append(worker)

    pulumi.export("master_ip", master.ipv4_address)

    return master, workers

import pulumi_hcloud as hcloud
import config


def create_firewall():
    firewall = hcloud.Firewall(
        "main-firewall",
        name="main-firewall",
        rules=[
            # HTTP/HTTPS — open to everyone (ingress traffic)
            hcloud.FirewallRuleArgs(
                direction="in",
                protocol="tcp",
                port="80",
                source_ips=["0.0.0.0/0", "::/0"],
            ),
            hcloud.FirewallRuleArgs(
                direction="in",
                protocol="tcp",
                port="443",
                source_ips=["0.0.0.0/0", "::/0"],
            ),
            # SSH — restricted to your IP
            hcloud.FirewallRuleArgs(
                direction="in",
                protocol="tcp",
                port="22",
                source_ips=[config.my_ip],
            ),
            # Kubernetes API — restricted to your IP
            hcloud.FirewallRuleArgs(
                direction="in",
                protocol="tcp",
                port="6443",
                source_ips=[config.my_ip],
            ),
            # k3s internal — Flannel VXLAN between nodes (private network only)
            hcloud.FirewallRuleArgs(
                direction="in",
                protocol="udp",
                port="8472",
                source_ips=[config.subnet_cidr],
            ),
            # k3s internal — kubelet API between nodes (private network only)
            hcloud.FirewallRuleArgs(
                direction="in",
                protocol="tcp",
                port="10250",
                source_ips=[config.subnet_cidr],
            ),
        ],
        labels={"env": "dev"},
    )

    return firewall

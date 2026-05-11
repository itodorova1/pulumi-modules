import pulumi
import pulumi_hcloud as hcloud
import config


def create_network():
    network = hcloud.Network(
        "main-network",
        name="main-network",
        ip_range=config.network_cidr,
        labels={"env": "dev"},
    )

    subnet = hcloud.NetworkSubnet(
        "main-subnet",
        network_id=network.id,
        type="cloud",
        network_zone="eu-central",
        ip_range=config.subnet_cidr,
        opts=pulumi.ResourceOptions(parent=network),
    )

    return network, subnet

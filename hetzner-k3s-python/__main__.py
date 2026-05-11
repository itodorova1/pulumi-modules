from network import create_network
from firewall import create_firewall
from cluster import create_cluster

network, subnet = create_network()
firewall = create_firewall()
master, workers = create_cluster(network, subnet, firewall)

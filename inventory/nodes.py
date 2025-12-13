"""
Utilitaires pour charger la configuration des nœuds depuis nodes.yaml
"""

import yaml
import os

NODES_FILE = os.path.join(os.path.dirname(__file__), 'nodes.yaml')


def load_nodes_config():
    """Charge la configuration depuis nodes.yaml"""
    try:
        with open(NODES_FILE, 'r') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        # Configuration par défaut si le fichier n'existe pas
        return {
            'storage_node': 'node6.lan',
            'workers': ['node6.lan'],
            'master': 'node6.lan'
        }


def get_storage_node():
    """
    Retourne le nœud de stockage.
    
    Returns:
        str: Nom d'hôte ou IP du nœud de stockage (ex: 'node6.lan')
    """
    config = load_nodes_config()
    return config.get('storage_node', 'node6.lan')


def get_workers():
    """
    Retourne la liste des nœuds workers.
    
    Returns:
        list: Liste des noms d'hôtes ou IPs des workers (ex: ['node6.lan'])
    """
    config = load_nodes_config()
    return config.get('workers', ['node6.lan'])


def get_master():
    """
    Retourne le nœud master.
    
    Returns:
        str: Nom d'hôte ou IP du nœud master (ex: 'node6.lan')
    """
    config = load_nodes_config()
    return config.get('master', 'node6.lan')


def get_influx_node():
    """
    Retourne le nœud InfluxDB.
    
    Si influx_node est défini dans nodes.yaml, l'utilise.
    Sinon, utilise storage_node par défaut.
    
    Returns:
        str: Nom d'hôte ou IP du nœud InfluxDB (ex: 'node6.lan' ou 'node7.lan')
    """
    config = load_nodes_config()
    # Si influx_node est défini, l'utiliser
    if 'influx_node' in config and config['influx_node']:
        return config['influx_node']
    # Sinon, utiliser storage_node par défaut
    return config.get('storage_node', 'node6.lan')


def get_ml_node():
    """
    Retourne le nœud dédié ML/IA.
    
    Si ml_node est défini dans nodes.yaml, l'utilise.
    Sinon, retourne None.
    
    Returns:
        str: Nom d'hôte ou IP du nœud ML (ex: 'node15.lan') ou None
    """
    config = load_nodes_config()
    return config.get('ml_node', None)


def get_influx_histo_node():
    """
    Retourne le nœud InfluxDB pour l'historique des chandelles.
    
    Si influx_histo_node est défini dans nodes.yaml, l'utilise.
    Sinon, utilise storage_node par défaut.
    
    Returns:
        str: Nom d'hôte ou IP du nœud InfluxDB pour l'historique (ex: 'node6.lan')
    """
    config = load_nodes_config()
    # Si influx_histo_node est défini, l'utiliser
    if 'influx_histo_node' in config and config['influx_histo_node']:
        return config['influx_histo_node']
    # Sinon, utiliser storage_node par défaut
    return config.get('storage_node', 'node6.lan')
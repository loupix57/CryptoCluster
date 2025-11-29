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


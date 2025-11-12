# Dispy Worker Service (systemd)

Installation et gestion du service systemd pour exécuter le worker dispynode sur chaque nœud.

## Installation

1) Copier le script worker sur le nœud

```bash
sudo cp scripts/dispy/dispy_worker.py /opt/dispy_worker.py
sudo chmod +x /opt/dispy_worker.py
```

2) Installer et activer le service

```bash
sudo cp scripts/dispy/dispy_worker.service /etc/systemd/system/dispy_worker.service
sudo systemctl daemon-reload
sudo systemctl enable dispy_worker.service
sudo systemctl start dispy_worker.service
```

## Configuration

IP locale du nœud:

```ini
Environment=DISPY_LOCAL_IP=192.168.1.180
```

IP du scheduler (optionnel si différent du client):

```ini
Environment=DISPY_SCHEDULER_IP=192.168.1.238
```

## Logs

journalctl (recommandé):

```bash
sudo journalctl -u dispy_worker -f
sudo journalctl -u dispy_worker -n 100
sudo journalctl -u dispy_worker --since today
```

Fichiers (si le script a pu écrire en local):

```bash
sudo tail -f /var/log/dispy_worker.log
```

## Commandes utiles

```bash
sudo systemctl status dispy_worker
sudo systemctl restart dispy_worker
sudo systemctl stop dispy_worker
```

## Dépannage

1) Le worker ne démarre pas:
- sudo journalctl -u dispy_worker -n 50
- id dispy
- which dispynode.py
- sudo -u dispy /opt/dispy_worker.py

2) Pas de logs:
- sudo ls -la /var/log/dispy_worker*
- sudo systemctl status dispy_worker
- sudo journalctl -u dispy_worker

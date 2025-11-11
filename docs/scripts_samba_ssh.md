# Samba + SSH clés publiques

Quand /home/pi est en 777 pour Samba, SSH refuse les clés publiques si le home est trop permissif.

## Solution 1 - Désactiver StrictModes (simple)

Automatique:

```powershell
.\scripts\ssh\configure_ssh_for_samba.ps1
```

Manuel sur chaque nœud:

```bash
sudo nano /etc/ssh/sshd_config
# Ajouter ou modifier
StrictModes no

sudo systemctl reload sshd
```

## Solution 2 - ACLs pour Samba (plus sécurisé)

```bash
sudo apt-get install acl
sudo setfacl -R -m u:sambauser:rwx /home/pi
sudo setfacl -R -d -m u:sambauser:rwx /home/pi
sudo chmod 755 /home/pi
```

## Solution 3 - Répertoire Samba séparé

```bash
sudo mkdir -p /srv/samba/share
sudo chown pi:pi /srv/samba/share
sudo chmod 777 /srv/samba/share
```

Extrait smb.conf:

```ini
[pi-home]
   path = /srv/samba/share
   valid users = pi
   read only = no
   create mask = 0777
   directory mask = 0777
```

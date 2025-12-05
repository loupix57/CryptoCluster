"""
Script pour configurer Twitter OAuth 2.0
Ajoute les clés dans le fichier .env
"""

import os
import sys

def setup_twitter_oauth():
    """Configure les clés Twitter OAuth 2.0 dans .env"""
    
    # Clés fournies
    client_id = "SDZxWTV2bjdNSm9OR1ZXbzQzbjU6MTpjaQ"
    client_secret = "ZvAxhN05piiYwaevB_tJHLSxNwdrWHAnBygk66MYcUn6xACxJD"
    
    env_file = ".env"
    
    # Vérifier si le fichier existe
    if not os.path.exists(env_file):
        print(f"⚠️  Fichier {env_file} non trouvé")
        print(f"   Création du fichier depuis env_example.txt...")
        
        if os.path.exists("env_example.txt"):
            with open("env_example.txt", "r", encoding="utf-8") as f:
                content = f.read()
            with open(env_file, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"   ✓ Fichier {env_file} créé")
        else:
            print(f"   ❌ env_example.txt non trouvé")
            return False
    
    # Lire le contenu actuel
    with open(env_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
    
    # Chercher et mettre à jour les lignes Twitter
    updated = False
    new_lines = []
    twitter_section_found = False
    
    for i, line in enumerate(lines):
        # Détecter la section Twitter
        if "TWITTER" in line.upper() or "X API" in line.upper():
            twitter_section_found = True
        
        # Mettre à jour CLIENT_ID
        if line.startswith("TWITTER_CLIENT_ID="):
            new_lines.append(f"TWITTER_CLIENT_ID={client_id}\n")
            updated = True
            continue
        
        # Mettre à jour CLIENT_SECRET
        if line.startswith("TWITTER_CLIENT_SECRET="):
            new_lines.append(f"TWITTER_CLIENT_SECRET={client_secret}\n")
            updated = True
            continue
        
        # Si on est dans la section Twitter et qu'on n'a pas encore ajouté les clés
        if twitter_section_found and not updated and line.strip() == "":
            # Ajouter les clés avant la ligne vide
            if "TWITTER_CLIENT_ID" not in "\n".join(new_lines):
                new_lines.append(f"TWITTER_CLIENT_ID={client_id}\n")
                new_lines.append(f"TWITTER_CLIENT_SECRET={client_secret}\n")
                updated = True
            new_lines.append(line)
            continue
        
        new_lines.append(line)
    
    # Si les clés n'ont pas été trouvées, les ajouter à la fin de la section Twitter
    if not updated:
        # Chercher la dernière ligne de la section Twitter
        for i in range(len(new_lines) - 1, -1, -1):
            if "TWITTER" in new_lines[i].upper() or "REDDIT" in new_lines[i].upper():
                # Insérer après cette ligne
                new_lines.insert(i + 1, f"TWITTER_CLIENT_ID={client_id}\n")
                new_lines.insert(i + 2, f"TWITTER_CLIENT_SECRET={client_secret}\n")
                updated = True
                break
    
    # Écrire le fichier mis à jour
    if updated:
        with open(env_file, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
        print(f"✓ Clés Twitter OAuth 2.0 ajoutées dans {env_file}")
        print(f"  Client ID: {client_id[:20]}...")
        print(f"  Client Secret: {client_secret[:20]}...")
        return True
    else:
        print(f"⚠️  Les clés Twitter semblent déjà être dans {env_file}")
        return False


if __name__ == "__main__":
    print("Configuration Twitter OAuth 2.0")
    print("=" * 50)
    
    success = setup_twitter_oauth()
    
    if success:
        print("\n✅ Configuration terminée !")
        print("\nTu peux maintenant tester avec :")
        print("  python social_data/examples/basic_usage.py")
    else:
        print("\n⚠️  Vérifie manuellement le fichier .env")


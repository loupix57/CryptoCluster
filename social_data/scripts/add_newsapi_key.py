"""
Script pour ajouter la clé NewsAPI dans .env
"""

import os
import re

def add_newsapi_key():
    """Ajoute la clé NewsAPI dans .env"""
    
    newsapi_key = "d405c19c72334a9db87802da35e99df6"
    env_file = ".env"
    
    # Vérifier si le fichier existe
    if not os.path.exists(env_file):
        print(f"⚠️  Fichier {env_file} non trouvé")
        if os.path.exists("env_example.txt"):
            with open("env_example.txt", "r", encoding="utf-8") as f:
                content = f.read()
            with open(env_file, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"✓ Fichier {env_file} créé")
        else:
            print("❌ env_example.txt non trouvé")
            return False
    
    # Lire le contenu
    with open(env_file, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Vérifier si la clé existe déjà
    if re.search(r"NEWSAPI_KEY\s*=", content):
        # Remplacer la valeur existante
        content = re.sub(
            r"NEWSAPI_KEY\s*=.*",
            f"NEWSAPI_KEY={newsapi_key}",
            content
        )
        print("✓ Clé NewsAPI mise à jour")
    else:
        # Ajouter la clé après la section NEWSAPI
        if "NEWSAPI" in content.upper():
            # Trouver la ligne NEWSAPI_KEY= et la remplacer ou ajouter
            if re.search(r"NEWSAPI_KEY\s*=\s*$", content, re.MULTILINE):
                content = re.sub(
                    r"NEWSAPI_KEY\s*=\s*$",
                    f"NEWSAPI_KEY={newsapi_key}",
                    content,
                    flags=re.MULTILINE
                )
            else:
                # Ajouter après la ligne NEWSAPI_KEY=
                content = re.sub(
                    r"(NEWSAPI_KEY\s*=)",
                    f"NEWSAPI_KEY={newsapi_key}",
                    content
                )
        else:
            # Ajouter à la fin de la section sociale
            if "# NEWSAPI" in content:
                content = content.replace(
                    "# NEWSAPI",
                    f"# NEWSAPI\nNEWSAPI_KEY={newsapi_key}"
                )
            else:
                content += f"\n# NewsAPI\nNEWSAPI_KEY={newsapi_key}\n"
        print("✓ Clé NewsAPI ajoutée")
    
    # Écrire le fichier
    with open(env_file, "w", encoding="utf-8") as f:
        f.write(content)
    
    return True


if __name__ == "__main__":
    print("Ajout de la clé NewsAPI dans .env...")
    print("=" * 50)
    
    success = add_newsapi_key()
    
    if success:
        print("\n✅ Configuration terminée !")
        print("\nTu peux maintenant tester avec :")
        print("  python social_data/examples/basic_usage.py")
    else:
        print("\n⚠️  Erreur lors de la configuration")


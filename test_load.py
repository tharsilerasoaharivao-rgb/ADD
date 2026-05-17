import pandas as pd

def load_csv_with_tt(filepath, sep=';', max_skip=20):
    """
    Charge un CSV et détecte automatiquement la ligne d'en-têtes
    où se trouve la colonne 'TT'.
    """
    for skip in range(max_skip):
        try:
            df = pd.read_csv(filepath, sep=sep, skiprows=skip)
            df.columns = df.columns.str.strip()  # Nettoie les noms de colonnes
            if 'TT' in df.columns:
                print(f"✅ Colonne 'TT' trouvée avec skiprows={skip}")
                return df
        except Exception:
            continue
    
    raise ValueError("❌ Impossible de trouver la colonne 'TT' dans le fichier.")

# 1. Charger le fichier et détecter automatiquement la bonne ligne
df = load_csv_with_tt("donnes-2025.csv")

# 2. Conversion de la colonne TT en numérique
df['TT'] = pd.to_numeric(df['TT'], errors='coerce')

# 3. Calcul du rendement journalier
df['Daily_Return'] = df['TT'].pct_change() * 100

# 4. Calcul des statistiques
mean_return = df['Daily_Return'].mean()
std_return = df['Daily_Return'].std()
min_return = df['Daily_Return'].min()
max_return = df['Daily_Return'].max()

# 5. Affichage des résultats
print("Moyenne :", mean_return)
print("Écart-type :", std_return)
print("Minimum :", min_return)
print("Maximum :", max_return)

# 6. Aperçu des données
print(df[['TT', 'Daily_Return']].head(10))

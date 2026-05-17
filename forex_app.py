import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import os

# ------------------------------
# 1. Chargement et nettoyage des données
# ------------------------------
def load_and_process_data(filepath):
    """
    Charge le fichier CSV, nettoie et extrait les colonnes nécessaires.
    Retourne un DataFrame avec les dates et les cours (TT Buying).
    """
    try:
        # Vérifier si le fichier existe
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Fichier non trouvé : {filepath}")
        
        print(f"Lecture du fichier : {filepath}")
        
        # Lecture du fichier en ignorant les lignes de commentaires
        # On cherche la ligne d'en-tête qui contient "COUNTRY;CURRENCY;CODE"
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Trouver la ligne d'en-tête
        header_line = None
        for i, line in enumerate(lines):
            if 'COUNTRY' in line and 'CURRENCY' in line and 'CODE' in line:
                header_line = i
                break
        
        if header_line is None:
            raise Exception("Ligne d'en-tête non trouvée dans le fichier")
        
        # Lire le CSV à partir de la ligne d'en-tête
        df = pd.read_csv(filepath, sep=';', encoding='utf-8', 
                        skiprows=header_line, on_bad_lines='skip')
        
        # Afficher les colonnes pour déboguer
        print(f"Colonnes trouvées : {df.columns.tolist()}")
        
        # Renommer les colonnes (en fonction de ce qui est réellement présent)
        expected_cols = ['COUNTRY', 'CURRENCY', 'CODE', 'UNITS', 'TT', 
                        'TC/DD', 'NOTES', 'TT.1', 'TC/DD.1', 'NOTES.1', 'RATE DATE']
        
        if len(df.columns) >= 11:
            df.columns = expected_cols[:len(df.columns)]
        else:
            # Si le nombre de colonnes est différent, garder les noms d'origine
            pass
        
        # Filtrer uniquement les lignes Euro
        df = df[df['CURRENCY'] == 'Euro']
        
        # Supprimer les lignes avec des valeurs manquantes critiques
        df = df.dropna(subset=['RATE DATE', 'TT'])
        
        # Convertir la date
        df['RATE DATE'] = pd.to_datetime(df['RATE DATE'], format='%d-%b-%Y', errors='coerce')
        
        # Convertir le taux (TT) en valeurs numériques (gérer les virgules comme séparateurs décimaux)
        df['TT'] = df['TT'].astype(str).str.replace(',', '.').astype(float)
        
        # Supprimer les lignes avec des dates invalides
        df = df.dropna(subset=['RATE DATE'])
        
        # Trier par date
        df = df.sort_values('RATE DATE')
        
        print(f"Données chargées : {len(df)} enregistrements valides")
        print(f"Période : du {df['RATE DATE'].min().date()} au {df['RATE DATE'].max().date()}")
        
        return df[['RATE DATE', 'TT']].rename(columns={'RATE DATE': 'Rate_Date', 'TT': 'TT_Buy'})
    
    except Exception as e:
        raise Exception(f"Erreur lors du chargement : {e}")

# ------------------------------
# 2. Analyse des rendements
# ------------------------------
def compute_returns(df):
    """
    Calcule les rendements journaliers, hebdomadaires, mensuels, et statistiques.
    """
    # Rendement journalier simple
    df['Daily_Return'] = df['TT_Buy'].pct_change() * 100
    
    # Rendement hebdomadaire (résampling par semaine, le vendredi)
    try:
        # Utiliser 'W-FRI' pour les semaines se terminant le vendredi
        weekly = df.set_index('Rate_Date')['TT_Buy'].resample('W-FRI').last()
        weekly_return = weekly.pct_change() * 100
        weekly_return = weekly_return.reset_index()
        weekly_return.columns = ['Rate_Date', 'Weekly_Return']
    except Exception as e:
        print(f"Erreur pour les rendements hebdomadaires : {e}")
        weekly_return = pd.DataFrame(columns=['Rate_Date', 'Weekly_Return'])
    
    # Rendement mensuel - Utiliser 'ME' (Month End) au lieu de 'M'
    try:
        monthly = df.set_index('Rate_Date')['TT_Buy'].resample('ME').last()
        monthly_return = monthly.pct_change() * 100
        monthly_return = monthly_return.reset_index()
        monthly_return.columns = ['Rate_Date', 'Monthly_Return']
    except Exception as e:
        print(f"Erreur pour les rendements mensuels : {e}")
        monthly_return = pd.DataFrame(columns=['Rate_Date', 'Monthly_Return'])
    
    # Statistiques générales
    cumulative_return = ((df['TT_Buy'].iloc[-1] / df['TT_Buy'].iloc[0]) - 1) * 100
    
    # Éviter les divisions par zéro
    std_daily = df['Daily_Return'].std()
    sharpe_ratio = df['Daily_Return'].mean() / std_daily if std_daily and std_daily != 0 else 0
    
    stats = {
        ' Rendement cumulé (%)': cumulative_return,
        'Rendement quotidien moyen (%)': df['Daily_Return'].mean(),
        'Écart-type du rendement quotidien  (%)': std_daily,
        'Rendement quotidien maximum (%)': df['Daily_Return'].max(),
        'Rendement quotidien minimum (%)': df['Daily_Return'].min(),
        'Ratio de Sharpe (approx)': sharpe_ratio
    }
    
    return df, weekly_return, monthly_return, stats

# ------------------------------
# 3. Interface graphique
# ------------------------------
class ForexApp:
    def __init__(self, root, df, weekly_returns, monthly_returns, stats):
        self.root = root
        self.root.title("Analyse des rendements Forex - Euro")
        self.root.geometry("1100x750")
        
        self.df = df
        self.weekly_returns = weekly_returns
        self.monthly_returns = monthly_returns
        self.stats = stats
        
        self.create_widgets()
        self.plot_prices()  # Afficher le graphique par défaut
    
    def create_widgets(self):
        # Frame pour les boutons
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)
        
        buttons = [
            ("📈 Cours TT (Buying)", self.plot_prices),
            ("📉 Rendements journaliers", self.plot_daily_returns),
            ("📊 Rendements hebdomadaires", self.plot_weekly_returns),
            ("📅 Rendements mensuels", self.plot_monthly_returns),
            ("ℹ️ Statistiques", self.show_stats),
            ("🚪 Quitter", self.root.quit)
        ]
        
        for i, (text, command) in enumerate(buttons):
            tk.Button(btn_frame, text=text, command=command, width=20).grid(row=0, column=i, padx=5, pady=5)
        
        # Frame pour le graphique
        self.figure, self.ax = plt.subplots(figsize=(12, 6))
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.root)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Frame pour les infos
        self.info_label = tk.Label(self.root, text="Sélectionnez un graphique", font=("Arial", 10), fg="gray")
        self.info_label.pack(pady=5)
    
    def clear_plot(self):
        self.ax.clear()
    
    def plot_prices(self):
        self.clear_plot()
        self.ax.plot(self.df['Rate_Date'], self.df['TT_Buy'], color='blue', linewidth=1.5, marker='o', markersize=2)
        self.ax.set_title("Évolution du cours TT Buying (Euro) - 2025", fontsize=14, fontweight='bold')
        self.ax.set_xlabel("Date", fontsize=12)
        self.ax.set_ylabel("Cours (devise locale)", fontsize=12)
        self.ax.grid(True, linestyle='--', alpha=0.6)
        self.ax.tick_params(axis='x', rotation=45)
        
        # Ajouter la valeur min et max
        min_val = self.df['TT_Buy'].min()
        max_val = self.df['TT_Buy'].max()
        min_date = self.df.loc[self.df['TT_Buy'].idxmin(), 'Rate_Date']
        max_date = self.df.loc[self.df['TT_Buy'].idxmax(), 'Rate_Date']
        
        self.ax.axhline(y=min_val, color='red', linestyle=':', alpha=0.5, label=f'Min: {min_val:.2f}')
        self.ax.axhline(y=max_val, color='green', linestyle=':', alpha=0.5, label=f'Max: {max_val:.2f}')
        self.ax.legend()
        
        self.figure.tight_layout()
        self.canvas.draw()
        self.info_label.config(text=f"Graphique : Cours TT Buying - Min: {min_val:.2f} le {min_date.date()}, Max: {max_val:.2f} le {max_date.date()}")
    
    def plot_daily_returns(self):
        self.clear_plot()
        daily_returns_clean = self.df[['Rate_Date', 'Daily_Return']].dropna()
        
        # Colorer en vert pour positif, rouge pour négatif
        colors = ['green' if x >= 0 else 'red' for x in daily_returns_clean['Daily_Return']]
        
        self.ax.bar(daily_returns_clean['Rate_Date'], daily_returns_clean['Daily_Return'], 
                    color=colors, alpha=0.7, width=1.5)
        self.ax.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
        self.ax.set_title("Rendements journaliers (%) - Euro", fontsize=14, fontweight='bold')
        self.ax.set_xlabel("Date", fontsize=12)
        self.ax.set_ylabel("Rendement (%)", fontsize=12)
        self.ax.grid(True, linestyle='--', alpha=0.6)
        self.ax.tick_params(axis='x', rotation=45)
        self.figure.tight_layout()
        self.canvas.draw()
        
        mean_return = daily_returns_clean['Daily_Return'].mean()
        self.info_label.config(text=f"Graphique : Rendements journaliers - Moyenne: {mean_return:.3f}%")
    
    def plot_weekly_returns(self):
        self.clear_plot()
        if not self.weekly_returns.empty:
            weekly_clean = self.weekly_returns.dropna()
            if not weekly_clean.empty:
                colors = ['green' if x >= 0 else 'red' for x in weekly_clean['Weekly_Return']]
                self.ax.bar(weekly_clean['Rate_Date'], weekly_clean['Weekly_Return'], 
                            color=colors, alpha=0.7, width=5)
                self.ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
                self.ax.set_title("Rendements hebdomadaires (%) - Euro", fontsize=14, fontweight='bold')
                self.ax.set_xlabel("Date (fin de semaine)", fontsize=12)
                self.ax.set_ylabel("Rendement (%)", fontsize=12)
                self.ax.grid(True, linestyle='--', alpha=0.6)
                self.ax.tick_params(axis='x', rotation=45)
                self.figure.tight_layout()
                self.canvas.draw()
                self.info_label.config(text=f"Graphique : Rendements hebdomadaires - {len(weekly_clean)} semaines")
            else:
                self.show_error("Pas assez de données pour les rendements hebdomadaires")
        else:
            self.show_error("Données hebdomadaires non disponibles")
    
    def plot_monthly_returns(self):
        self.clear_plot()
        if not self.monthly_returns.empty:
            monthly_clean = self.monthly_returns.dropna()
            if not monthly_clean.empty:
                colors = ['green' if x >= 0 else 'red' for x in monthly_clean['Monthly_Return']]
                self.ax.bar(monthly_clean['Rate_Date'], monthly_clean['Monthly_Return'], 
                            color=colors, alpha=0.7, width=15)
                self.ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
                self.ax.set_title("Rendements mensuels (%) - Euro", fontsize=14, fontweight='bold')
                self.ax.set_xlabel("Date (fin de mois)", fontsize=12)
                self.ax.set_ylabel("Rendement (%)", fontsize=12)
                self.ax.grid(True, linestyle='--', alpha=0.6)
                self.ax.tick_params(axis='x', rotation=45)
                self.figure.tight_layout()
                self.canvas.draw()
                self.info_label.config(text=f"Graphique : Rendements mensuels - {len(monthly_clean)} mois")
            else:
                self.show_error("Pas assez de données pour les rendements mensuels")
        else:
            self.show_error("Données mensuelles non disponibles")
    
    def show_stats(self):
        stats_text = "\n".join([f"{k}: {v:.4f}" for k, v in self.stats.items()])
        messagebox.showinfo("Statistiques des rendements", stats_text)
    
    def show_error(self, message):
        messagebox.showerror("Erreur", message)
        self.info_label.config(text=message)

# ------------------------------
# 4. Programme principal
# ------------------------------
def main():
    # Utiliser le bon nom de fichier
    file_path = "donnes-2025.csv"
    
    # Si le fichier n'existe pas, essayer un chemin alternatif
    if not os.path.exists(file_path):
        # Chercher dans le répertoire courant
        current_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(current_dir, "donnes-2025.csv")
    
    try:
        print("Chargement des données...")
        df = load_and_process_data(file_path)
        
        if len(df) < 2:
            raise Exception("Pas assez de données pour l'analyse (minimum 2 enregistrements requis)")
        
        print("Calcul des rendements...")
        df, weekly, monthly, stats = compute_returns(df)
        
        print("Affichage des statistiques sommaires :")
        for k, v in stats.items():
            print(f"  {k}: {v:.4f}")
        
        print("\nLancement de l'interface graphique...")
        root = tk.Tk()
        app = ForexApp(root, df, weekly, monthly, stats)
        root.mainloop()
        
    except Exception as e:
        print(f"\n❌ Erreur : {e}")
        input("\nAppuyez sur Entrée pour quitter...")

if __name__ == "__main__":
    main()
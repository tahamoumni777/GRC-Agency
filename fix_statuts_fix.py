import sqlite3
import pandas as pd

DB_PATH = r"C:\Rec-system-main\dist\GRC_Engine\reclamations.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Voir les statuts actuels dans la base
cursor.execute("SELECT DISTINCT statut, COUNT(*) FROM interventions GROUP BY statut")
rows = cursor.fetchall()
print("📋 Statuts actuels dans la base :")
for r in rows:
    print(f"  '{r[0]}' → {r[1]} interventions")

# Règle de mapping :
# - Si date_executee est renseignée → 'executee'
# - Sinon si date_programmee est renseignée → 'en_cours'
# - Sinon → 'nouvelle'

print("\n🔄 Mise à jour des statuts...")

# executee : date_executee renseignée
cursor.execute("""
    UPDATE interventions
    SET statut = 'executee'
    WHERE date_executee IS NOT NULL
    AND statut NOT IN ('nouvelle', 'en_cours', 'executee')
""")
print(f"  ✅ Marquées 'executee' : {cursor.rowcount}")

# en_cours : date_programmee renseignée mais pas date_executee
cursor.execute("""
    UPDATE interventions
    SET statut = 'en_cours'
    WHERE date_programmee IS NOT NULL
    AND date_executee IS NULL
    AND statut NOT IN ('nouvelle', 'en_cours', 'executee')
""")
print(f"  ✅ Marquées 'en_cours' : {cursor.rowcount}")

# nouvelle : tout le reste
cursor.execute("""
    UPDATE interventions
    SET statut = 'nouvelle'
    WHERE statut NOT IN ('nouvelle', 'en_cours', 'executee')
""")
print(f"  ✅ Marquées 'nouvelle' : {cursor.rowcount}")

conn.commit()

# Vérification finale
cursor.execute("SELECT DISTINCT statut, COUNT(*) FROM interventions GROUP BY statut")
rows = cursor.fetchall()
print("\n✅ Statuts après correction :")
for r in rows:
    print(f"  '{r[0]}' → {r[1]} interventions")

conn.close()
print("\n🎉 Correction terminée ! Relance ta plateforme.")

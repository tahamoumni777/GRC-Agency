import sqlite3

DB_PATH = r"C:\Rec-system-main\reclamations.db"
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

print("=" * 50)
print("📊 DIAGNOSTIC BASE DE DONNÉES")
print("=" * 50)

# Total interventions
cursor.execute("SELECT COUNT(*) FROM interventions")
print(f"\n✅ Total interventions : {cursor.fetchone()[0]}")

# Statuts
cursor.execute("SELECT statut, COUNT(*) FROM interventions GROUP BY statut")
print("\n📋 Répartition par statut :")
for r in cursor.fetchall():
    print(f"  '{r[0]}' → {r[1]}")

# secteur_id null ?
cursor.execute("SELECT COUNT(*) FROM interventions WHERE secteur_id IS NULL")
print(f"\n⚠️  Interventions sans secteur_id : {cursor.fetchone()[0]}")

# type_lancement_id null ?
cursor.execute("SELECT COUNT(*) FROM interventions WHERE type_lancement_id IS NULL")
print(f"⚠️  Interventions sans type_lancement_id : {cursor.fetchone()[0]}")

# created_by_id null ?
cursor.execute("SELECT COUNT(*) FROM interventions WHERE created_by_id IS NULL")
print(f"⚠️  Interventions sans created_by_id : {cursor.fetchone()[0]}")

# Aperçu des 3 premières interventions importées
print("\n🔍 Aperçu des 3 premières interventions :")
cursor.execute("""
    SELECT id, numero_intervention, statut, secteur_id, type_lancement_id, created_by_id
    FROM interventions ORDER BY id DESC LIMIT 3
""")
for r in cursor.fetchall():
    print(f"  id={r[0]} | num={r[1]} | statut={r[2]} | secteur_id={r[3]} | type_id={r[4]} | created_by={r[5]}")

# Utilisateurs
print("\n👥 Utilisateurs :")
cursor.execute("SELECT id, username, role, is_active FROM users")
for r in cursor.fetchall():
    print(f"  id={r[0]} | {r[1]} | {r[2]} | actif={r[3]}")

conn.close()
print("\n" + "=" * 50)

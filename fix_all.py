import sqlite3
from datetime import datetime

DB_PATH = r"C:\Rec-system-main\dist\GRC_Engine\reclamations.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

print("=" * 60)
print("🔧 CORRECTION COMPLÈTE DE LA BASE DE DONNÉES")
print("=" * 60)

# ── Diagnostic avant correction ───────────────────────────────
cursor.execute("SELECT COUNT(*) FROM interventions")
print(f"\n📊 Total interventions : {cursor.fetchone()[0]}")

cursor.execute("SELECT statut, COUNT(*) FROM interventions GROUP BY statut")
print("📋 Statuts avant correction :")
for r in cursor.fetchall():
    print(f"  '{r[0]}' → {r[1]}")

cursor.execute("SELECT COUNT(*) FROM interventions WHERE created_at IS NULL")
print(f"⚠️  created_at NULL : {cursor.fetchone()[0]}")

# ── FIX 1 : Ajouter num_contrat si absent ─────────────────────
print("\n🔄 FIX 1 : Vérification colonne num_contrat...")
cursor.execute("PRAGMA table_info(interventions)")
columns = [row[1] for row in cursor.fetchall()]
if 'num_contrat' not in columns:
    cursor.execute("ALTER TABLE interventions ADD COLUMN num_contrat TEXT")
    print("  ✅ Colonne num_contrat ajoutée")
else:
    print("  ✅ Colonne num_contrat déjà présente")

# ── FIX 2 : Corriger les statuts ──────────────────────────────
print("\n🔄 FIX 2 : Correction des statuts...")

cursor.execute("""
    UPDATE interventions SET statut = 'executee'
    WHERE date_executee IS NOT NULL
    AND statut NOT IN ('nouvelle', 'en_cours', 'executee')
""")
print(f"  ✅ 'executee' : {cursor.rowcount}")

cursor.execute("""
    UPDATE interventions SET statut = 'en_cours'
    WHERE date_programmee IS NOT NULL AND date_executee IS NULL
    AND statut NOT IN ('nouvelle', 'en_cours', 'executee')
""")
print(f"  ✅ 'en_cours' : {cursor.rowcount}")

cursor.execute("""
    UPDATE interventions SET statut = 'nouvelle'
    WHERE statut NOT IN ('nouvelle', 'en_cours', 'executee')
""")
print(f"  ✅ 'nouvelle' : {cursor.rowcount}")

# ── FIX 3 : Remplir created_at ────────────────────────────────
print("\n🔄 FIX 3 : Remplissage de created_at...")

cursor.execute("""
    UPDATE interventions
    SET created_at = date_lancee
    WHERE created_at IS NULL AND date_lancee IS NOT NULL
""")
print(f"  ✅ created_at remplis depuis date_lancee : {cursor.rowcount}")

cursor.execute("""
    UPDATE interventions
    SET created_at = datetime('now')
    WHERE created_at IS NULL
""")
print(f"  ✅ created_at fallback (now) : {cursor.rowcount}")

# ── FIX 4 : Remplir updated_at ────────────────────────────────
print("\n🔄 FIX 4 : Remplissage de updated_at...")
cursor.execute("""
    UPDATE interventions
    SET updated_at = created_at
    WHERE updated_at IS NULL
""")
print(f"  ✅ updated_at remplis : {cursor.rowcount}")

# ── Commit ─────────────────────────────────────────────────────
conn.commit()

# ── Diagnostic final ──────────────────────────────────────────
print("\n" + "=" * 60)
print("✅ RÉSULTAT FINAL")
print("=" * 60)

cursor.execute("SELECT COUNT(*) FROM interventions")
print(f"\n📊 Total interventions : {cursor.fetchone()[0]}")

cursor.execute("SELECT statut, COUNT(*) FROM interventions GROUP BY statut ORDER BY COUNT(*) DESC")
print("📋 Statuts après correction :")
for r in cursor.fetchall():
    print(f"  '{r[0]}' → {r[1]}")

cursor.execute("SELECT COUNT(*) FROM interventions WHERE created_at IS NULL")
print(f"⚠️  created_at NULL restants : {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM interventions WHERE num_contrat IS NOT NULL")
print(f"📄 Interventions avec num_contrat : {cursor.fetchone()[0]}")

print("\n🔍 5 interventions les plus récentes :")
cursor.execute("""
    SELECT numero_intervention, num_contrat, statut, created_at
    FROM interventions
    ORDER BY created_at DESC
    LIMIT 5
""")
for r in cursor.fetchall():
    print(f"  {r[0]} | contrat={r[1]} | {r[2]} | {r[3]}")

conn.close()
print("\n🎉 Toutes les corrections appliquées !")
print("   → Relance l'application avec Lancer_GRC.bat")

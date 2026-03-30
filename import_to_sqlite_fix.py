import pandas as pd
import sqlite3
import re

# ─── CONFIG ───────────────────────────────────────────────────────────────────
EXCEL_PATH = r"etat_globale_corrected.xlsx"
DB_PATH    = r"C:\Rec-system-main\dist\GRC_Engine\reclamations.db"
# ──────────────────────────────────────────────────────────────────────────────

def extract_numero_and_statut(value):
    value = str(value).strip()
    match = re.match(r'N°(\d+)\s*-\s*(.+)', value)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return value, ""

def main():
    print("📂 Lecture du fichier Excel...")
    df = pd.read_excel(EXCEL_PATH, header=3)
    df = df.drop(columns=[df.columns[0]])
    df.columns = [
        'numero_intervention', 'num_contrat', 'adresse', 'numero_client',
        'nom_client', 'secteur', 'identifiant_geographique', 'date_lancee',
        'entite_charge', 'date_limite', 'date_programmee', 'date_executee',
        'assigned_to', 'famille_lancement', 'type_lancement'
    ]
    print(f"✅ {len(df)} lignes trouvées dans le fichier Excel.")

    df[['numero_intervention', 'statut']] = df['numero_intervention'].apply(
        lambda x: pd.Series(extract_numero_and_statut(x))
    )

    for date_col in ['date_lancee', 'date_limite', 'date_programmee', 'date_executee']:
        df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        df[date_col] = df[date_col].apply(
            lambda x: x.strftime('%Y-%m-%d %H:%M:%S') if pd.notna(x) else None
        )

    print(f"🔌 Connexion à {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cursor.fetchall()]
    print(f"📋 Tables disponibles : {tables}")

    # ── Secteurs ──────────────────────────────────────────────────────────────
    secteur_map = {}
    if 'secteurs' in tables:
        for s in df['secteur'].dropna().unique():
            code = s.split()[0] if s else s
            cursor.execute("SELECT id FROM secteurs WHERE code = ?", (code,))
            row = cursor.fetchone()
            if row:
                secteur_map[s] = row[0]
            else:
                cursor.execute("INSERT OR IGNORE INTO secteurs (code, name) VALUES (?, ?)", (code, s))
                secteur_map[s] = cursor.lastrowid
        print(f"  ✅ Secteurs traités : {len(secteur_map)}")

    # ── Familles lancement ────────────────────────────────────────────────────
    famille_map = {}
    if 'familles_lancement' in tables:
        for f in df['famille_lancement'].dropna().unique():
            code = f.split()[0] if f else f
            cursor.execute("SELECT id FROM familles_lancement WHERE code = ?", (code,))
            row = cursor.fetchone()
            if row:
                famille_map[f] = row[0]
            else:
                cursor.execute("INSERT OR IGNORE INTO familles_lancement (code, name) VALUES (?, ?)", (code, f))
                famille_map[f] = cursor.lastrowid
        print(f"  ✅ Familles de lancement traitées : {len(famille_map)}")

    # ── Types lancement ───────────────────────────────────────────────────────
    type_map = {}
    if 'types_lancement' in tables:
        for _, row_t in df[['famille_lancement', 'type_lancement']].dropna().drop_duplicates().iterrows():
            t = row_t['type_lancement']
            f = row_t['famille_lancement']
            code = t.split()[0] if t else t
            famille_id = famille_map.get(f)
            cursor.execute("SELECT id FROM types_lancement WHERE code = ?", (code,))
            row = cursor.fetchone()
            if row:
                type_map[t] = row[0]
            else:
                cursor.execute("INSERT OR IGNORE INTO types_lancement (code, name, famille_id) VALUES (?, ?, ?)", (code, t, famille_id))
                type_map[t] = cursor.lastrowid
        print(f"  ✅ Types de lancement traités : {len(type_map)}")

    # ── Récupérer created_by_id ───────────────────────────────────────────────
    created_by_id = None
    cursor.execute("SELECT id, username, role FROM users ORDER BY id LIMIT 10")
    users = cursor.fetchall()
    if users:
        print(f"\n👥 Utilisateurs disponibles :")
        for u in users:
            print(f"  id={u[0]} | username={u[1]} | role={u[2]}")
        admin = next((u for u in users if u[2] and 'admin' in u[2].lower()), None)
        created_by_id = admin[0] if admin else users[0][0]
        print(f"  → Utilisation de l'id={created_by_id} comme created_by_id\n")
    else:
        print("❌ Aucun utilisateur trouvé dans 'users'. Ajoute un utilisateur d'abord.")
        conn.close()
        return

    # ── Interventions ─────────────────────────────────────────────────────────
    inserted = 0
    skipped  = 0

    if 'interventions' in tables:
        for _, row in df.iterrows():
            numero = f"N°{row['numero_intervention']}"
            cursor.execute("SELECT id FROM interventions WHERE numero_intervention = ?", (numero,))
            if cursor.fetchone():
                skipped += 1
                continue

            secteur_id        = secteur_map.get(row['secteur'])
            type_lancement_id = type_map.get(row['type_lancement'])

            cursor.execute("""
                INSERT INTO interventions (
                    numero_intervention, num_contrat, adresse,
                    numero_client, nom_client, secteur_id,
                    type_lancement_id, statut,
                    date_lancee, date_programmee, date_executee, date_limite,
                    entite_charge, created_by_id, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                numero,
                str(row['num_contrat']) if pd.notna(row['num_contrat']) else None,
                row['adresse'] if pd.notna(row['adresse']) else None,
                str(row['numero_client']) if pd.notna(row['numero_client']) else None,
                row['nom_client'] if pd.notna(row['nom_client']) else None,
                secteur_id,
                type_lancement_id,
                row['statut'] if pd.notna(row['statut']) else None,
                row['date_lancee'],
                row['date_programmee'],
                row['date_executee'],
                row['date_limite'],
                row['entite_charge'] if pd.notna(row['entite_charge']) else None,
                created_by_id,
                None
            ))
            inserted += 1

        conn.commit()
        print(f"🎉 Import terminé !")
        print(f"  ✅ Insertions réussies : {inserted}")
        print(f"  ⏭️  Déjà existantes (ignorées) : {skipped}")
    else:
        print("❌ Table 'interventions' introuvable dans la base de données.")

    conn.close()

if __name__ == "__main__":
    main()

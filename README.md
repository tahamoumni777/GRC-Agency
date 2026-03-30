# 🎫 GRC - Gestion des Réclamations Clientèle

> Application Web de Digitalisation du Suivi des Réclamations - Division Clientèle

![Dashboard](https://img.shields.io/badge/Dashboard-KPIs-blue)
![Flask](https://img.shields.io/badge/Flask-3.0-green)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-purple)

## 📋 Description

Cette application web modernise et automatise le système de gestion des réclamations (anciennement géré via des fichiers Excel manuels). Elle permet un suivi en temps réel, la réduction des erreurs de saisie, et la génération automatique de rapports (KPIs).

## ✨ Fonctionnalités

### Module de Gestion des Tickets (CRUD)
- ✅ Formulaire numérique avec menus déroulants standardisés
- ✅ Vue tableau avec filtres (statut, secteur, dates, recherche)
- ✅ Vue Kanban (Nouvelle → En cours → Exécutée)
- ✅ Horodatage automatique lors du passage à "Exécutée"

### Module d'Automatisation
- ✅ Calcul automatique du délai de traitement (jours)
- ✅ Évaluation automatique du respect des délais (OUI/NON)
- ✅ Alertes visuelles pour les interventions hors délai

### Tableau de Bord (Dashboard)
- 📊 **Cadence Mensuelle** : Courbe d'évolution des réclamations
- 🗺️ **Répartition par Secteur** : Graphique à barres
- 🎯 **Respect des Délais** : Graphique circulaire (pie chart)
- 📈 **Typologie** : Répartition par type de lancement

### Exports
- 📥 Excel (.xlsx)
- 📥 CSV
- 📥 PDF (pour réunions de direction)

## 👥 Rôles Utilisateurs

| Rôle | Permissions |
|------|-------------|
| **Agent de Saisie** | Crée les nouveaux tickets de réclamation |
| **Manager / Chef de Cellule** | Assigne les tâches, consulte les statistiques, gère les utilisateurs |
| **Technicien** | Met à jour le statut sur le terrain, valide les exécutions |

## 🚀 Installation

```bash
# Cloner le repository
git clone <repository-url>
cd project

# Installer les dépendances
pip install -r requirements.txt

# Lancer l'application
python app.py
```

L'application sera accessible à : **http://localhost:12000**

## 🔐 Comptes de Démonstration

| Utilisateur | Mot de passe | Rôle |
|-------------|--------------|------|
| admin | admin123 | Manager |
| agent1 | agent123 | Agent de Saisie |
| tech1 | tech123 | Technicien |

## 🛠️ Stack Technique

- **Backend** : Python 3, Flask 3.0
- **Base de données** : SQLite (compatible PostgreSQL)
- **Frontend** : Bootstrap 5.3, Chart.js 4.4
- **Authentification** : Flask-Login
- **Exports** : pandas, openpyxl, reportlab

## 📁 Structure du Projet

```
├── app.py              # Application Flask principale
├── config.py           # Configuration
├── models.py           # Modèles SQLAlchemy
├── requirements.txt    # Dépendances Python
├── static/
│   ├── css/style.css   # Styles personnalisés
│   └── js/app.js       # JavaScript
└── templates/
    ├── base.html
    ├── login.html
    ├── dashboard.html
    ├── interventions/
    └── users/
```

## 📊 Modèle de Données

- **Intervention** : N° Intervention, Client, Adresse, Secteur, Type, Dates, Statut
- **User** : Authentification et gestion des rôles
- **Secteur** : Zones géographiques
- **FamilleLancement** : Catégories (Compteur Eau, Réclamations, Travaux)
- **TypeLancement** : Types spécifiques
- **ActivityLog** : Journal d'audit

## 📱 Responsive Design

L'application est accessible sur :
- 💻 PC de bureau
- 📱 Tablettes (pour techniciens terrain)

---

**Développé pour la Division Clientèle** | © 2026

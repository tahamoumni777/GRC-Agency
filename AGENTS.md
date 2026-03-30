# GRC - Gestion des Réclamations Clientèle

## Project Overview
Application web de digitalisation du suivi des réclamations pour la Division Clientèle.

## Tech Stack
- **Backend**: Flask 3.0, Flask-SQLAlchemy, Flask-Login, Flask-WTF
- **Database**: SQLite (can migrate to PostgreSQL)
- **Frontend**: Bootstrap 5, Chart.js for visualizations
- **Export**: pandas, openpyxl (Excel), reportlab (PDF)

## Project Structure
```
/workspace/project/
├── app.py              # Main Flask application
├── config.py           # Configuration settings
├── models.py           # SQLAlchemy models
├── requirements.txt    # Python dependencies
├── reclamations.db     # SQLite database
├── static/
│   ├── css/style.css   # Custom CSS
│   └── js/app.js       # JavaScript utilities
└── templates/
    ├── base.html
    ├── login.html
    ├── dashboard.html
    ├── interventions/
    │   ├── list.html
    │   ├── kanban.html
    │   ├── form.html
    │   └── detail.html
    └── users/
        ├── list.html
        └── form.html
```

## Running the Application
```bash
pip install -r requirements.txt
python app.py
```
Access at: http://localhost:12000

## User Credentials (Demo)
- **Manager**: admin / admin123
- **Agent**: agent1 / agent123
- **Technicien**: tech1 / tech123

## Key Features
1. **Authentication**: Role-based access (agent, manager, technicien)
2. **Ticket CRUD**: Create, Read, Update interventions
3. **Kanban View**: Drag-and-drop status management
4. **Dashboard**: KPIs with Chart.js (monthly trends, sector distribution, deadline compliance)
5. **Exports**: Excel, CSV, PDF generation
6. **Automation**: Auto-timestamp on execution, deadline calculation

## Database Models
- `User`: Authentication and roles
- `Intervention`: Main ticket entity
- `Secteur`: Geographic zones
- `FamilleLancement`: Category families
- `TypeLancement`: Specific types
- `ActivityLog`: Audit trail

## Common Issues
- If port 12000 is busy, kill existing processes: `kill -9 $(ps aux | grep 'python app.py' | awk '{print $2}')`
- Database reset: Delete `reclamations.db` and restart app

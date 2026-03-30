from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, send_file
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from datetime import datetime, timedelta
from functools import wraps
import io
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

from config import Config
from models import db, User, Secteur, FamilleLancement, TypeLancement, Intervention, ActivityLog

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

# Add now() function to Jinja2 templates
@app.context_processor
def utility_processor():
    return {'now': datetime.now}

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Veuillez vous connecter pour accéder à cette page.'
login_manager.login_message_category = 'warning'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if current_user.role not in roles:
                flash('Vous n\'avez pas les permissions nécessaires.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def log_activity(action, intervention_id=None, details=None):
    log = ActivityLog(
        user_id=current_user.id,
        intervention_id=intervention_id,
        action=action,
        details=details
    )
    db.session.add(log)
    db.session.commit()


# Routes - Authentication
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password) and user.is_active:
            login_user(user)
            log_activity('Connexion')
            flash('Connexion réussie!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Identifiants invalides ou compte désactivé.', 'danger')
    
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    log_activity('Déconnexion')
    logout_user()
    flash('Vous avez été déconnecté.', 'info')
    return redirect(url_for('login'))


# Routes - Dashboard
@app.route('/dashboard')
@login_required
def dashboard():
    # Statistics
    total_interventions = Intervention.query.count()
    nouvelles = Intervention.query.filter_by(statut='nouvelle').count()
    en_cours = Intervention.query.filter_by(statut='en_cours').count()
    executees = Intervention.query.filter_by(statut='executee').count()
    
    # Respect des délais
    interventions_avec_delai = Intervention.query.filter(
        Intervention.date_executee.isnot(None),
        Intervention.date_limite.isnot(None)
    ).all()
    
    dans_delai = sum(1 for i in interventions_avec_delai if i.date_executee <= i.date_limite)
    hors_delai = len(interventions_avec_delai) - dans_delai
    
    # Recent interventions
    recent_interventions = Intervention.query.order_by(
        Intervention.created_at.desc()
    ).limit(10).all()
    
    # Monthly data for chart (last 6 months)
    monthly_data = []
    for i in range(5, -1, -1):
        date_start = datetime.now().replace(day=1) - timedelta(days=i*30)
        date_end = date_start + timedelta(days=30)
        count = Intervention.query.filter(
            Intervention.date_lancee >= date_start,
            Intervention.date_lancee < date_end
        ).count()
        monthly_data.append({
            'month': date_start.strftime('%B %Y'),
            'count': count
        })
    
    # By sector
    secteurs_data = db.session.query(
        Secteur.name,
        db.func.count(Intervention.id)
    ).join(Intervention).group_by(Secteur.id).all()
    secteurs_data = [[name, count] for name, count in secteurs_data]
    
    # By type
    types_data = db.session.query(
        TypeLancement.name,
        db.func.count(Intervention.id)
    ).join(Intervention).group_by(TypeLancement.id).all()
    types_data = [[name, count] for name, count in types_data]
    
    return render_template('dashboard.html',
        total=total_interventions,
        nouvelles=nouvelles,
        en_cours=en_cours,
        executees=executees,
        dans_delai=dans_delai,
        hors_delai=hors_delai,
        recent_interventions=recent_interventions,
        monthly_data=monthly_data,
        secteurs_data=secteurs_data,
        types_data=types_data
    )


# Routes - Interventions CRUD
@app.route('/interventions')
@login_required
def interventions_list():
    # Filters
    statut = request.args.get('statut', '')
    secteur_id = request.args.get('secteur', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    search = request.args.get('search', '')
    
    query = Intervention.query
    
    if statut:
        query = query.filter_by(statut=statut)
    if secteur_id:
        query = query.filter_by(secteur_id=secteur_id)
    if date_from:
        query = query.filter(Intervention.date_lancee >= datetime.strptime(date_from, '%Y-%m-%d'))
    if date_to:
        query = query.filter(Intervention.date_lancee <= datetime.strptime(date_to, '%Y-%m-%d'))
    if search:
        query = query.filter(
            db.or_(
                Intervention.numero_intervention.contains(search),
                Intervention.numero_client.contains(search),
                Intervention.nom_client.contains(search)
            )
        )
    
    interventions = query.order_by(Intervention.date_lancee.desc()).all()
    secteurs = Secteur.query.all()
    
    return render_template('interventions/list.html',
        interventions=interventions,
        secteurs=secteurs,
        filters={'statut': statut, 'secteur': secteur_id, 'date_from': date_from, 'date_to': date_to, 'search': search}
    )


@app.route('/interventions/kanban')
@login_required
def interventions_kanban():
    nouvelles = Intervention.query.filter_by(statut='nouvelle').order_by(Intervention.date_lancee.desc()).all()
    en_cours = Intervention.query.filter_by(statut='en_cours').order_by(Intervention.date_lancee.desc()).all()
    executees = Intervention.query.filter_by(statut='executee').order_by(Intervention.date_executee.desc()).limit(20).all()
    
    return render_template('interventions/kanban.html',
        nouvelles=nouvelles,
        en_cours=en_cours,
        executees=executees
    )


@app.route('/interventions/new', methods=['GET', 'POST'])
@login_required
@role_required('agent', 'manager')
def intervention_new():
    if request.method == 'POST':
        # Generate unique intervention number
        last_intervention = Intervention.query.order_by(Intervention.id.desc()).first()
        next_num = (last_intervention.id + 1) if last_intervention else 1
        numero_intervention = f"INT-{datetime.now().year}-{next_num:06d}"
        
        date_limite = None
        if request.form.get('date_limite'):
            date_limite = datetime.strptime(request.form.get('date_limite'), '%Y-%m-%d')
        
        date_programmee = None
        if request.form.get('date_programmee'):
            date_programmee = datetime.strptime(request.form.get('date_programmee'), '%Y-%m-%d')
        
        intervention = Intervention(
            numero_intervention=numero_intervention,
            num_contrat=request.form.get('num_contrat'),
            numero_client=request.form.get('numero_client'),
            nom_client=request.form.get('nom_client'),
            adresse=request.form.get('adresse'),
            secteur_id=request.form.get('secteur_id'),
            type_lancement_id=request.form.get('type_lancement_id'),
            date_programmee=date_programmee,
            date_limite=date_limite,
            entite_charge=request.form.get('entite_charge', '15CE C-DEV. CELLULE ENQUETES'),
            notes=request.form.get('notes'),
            created_by_id=current_user.id
        )
        
        db.session.add(intervention)
        db.session.commit()
        
        log_activity('Création intervention', intervention.id, f'Intervention {numero_intervention} créée')
        flash(f'Intervention {numero_intervention} créée avec succès!', 'success')
        return redirect(url_for('interventions_list'))
    
    secteurs = Secteur.query.all()
    familles = FamilleLancement.query.all()
    
    return render_template('interventions/form.html',
        intervention=None,
        secteurs=secteurs,
        familles=familles,
        action='new'
    )


@app.route('/interventions/<int:id>')
@login_required
def intervention_detail(id):
    intervention = Intervention.query.get_or_404(id)
    activities = ActivityLog.query.filter_by(intervention_id=id).order_by(ActivityLog.created_at.desc()).all()
    return render_template('interventions/detail.html', intervention=intervention, activities=activities)


@app.route('/interventions/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@role_required('agent', 'manager')
def intervention_edit(id):
    intervention = Intervention.query.get_or_404(id)
    
    if request.method == 'POST':
        intervention.num_contrat = request.form.get('num_contrat')
        intervention.numero_client = request.form.get('numero_client')
        intervention.nom_client = request.form.get('nom_client')
        intervention.adresse = request.form.get('adresse')
        intervention.secteur_id = request.form.get('secteur_id')
        intervention.type_lancement_id = request.form.get('type_lancement_id')
        intervention.entite_charge = request.form.get('entite_charge')
        intervention.notes = request.form.get('notes')
        
        if request.form.get('date_programmee'):
            intervention.date_programmee = datetime.strptime(request.form.get('date_programmee'), '%Y-%m-%d')
        if request.form.get('date_limite'):
            intervention.date_limite = datetime.strptime(request.form.get('date_limite'), '%Y-%m-%d')
        
        db.session.commit()
        log_activity('Modification intervention', intervention.id, f'Intervention {intervention.numero_intervention} modifiée')
        flash('Intervention mise à jour!', 'success')
        return redirect(url_for('intervention_detail', id=id))
    
    secteurs = Secteur.query.all()
    familles = FamilleLancement.query.all()
    
    return render_template('interventions/form.html',
        intervention=intervention,
        secteurs=secteurs,
        familles=familles,
        action='edit'
    )


@app.route('/interventions/<int:id>/update-status', methods=['POST'])
@login_required
def intervention_update_status(id):
    intervention = Intervention.query.get_or_404(id)
    new_status = request.form.get('statut') or request.json.get('statut')
    
    old_status = intervention.statut
    intervention.statut = new_status
    
    if new_status == 'executee':
        intervention.mark_as_executed()
    
    db.session.commit()
    log_activity('Changement statut', intervention.id, f'Statut changé de {old_status} à {new_status}')
    
    if request.headers.get('Content-Type') == 'application/json':
        return jsonify({'success': True, 'message': 'Statut mis à jour'})
    
    flash('Statut mis à jour!', 'success')
    return redirect(url_for('intervention_detail', id=id))


@app.route('/interventions/<int:id>/assign', methods=['POST'])
@login_required
@role_required('manager')
def intervention_assign(id):
    intervention = Intervention.query.get_or_404(id)
    user_id = request.form.get('assigned_to_id')
    
    intervention.assigned_to_id = user_id if user_id else None
    if intervention.statut == 'nouvelle' and user_id:
        intervention.statut = 'en_cours'
    
    db.session.commit()
    
    user = User.query.get(user_id) if user_id else None
    log_activity('Assignation', intervention.id, f'Assigné à {user.full_name if user else "personne"}')
    
    flash('Assignation mise à jour!', 'success')
    return redirect(url_for('intervention_detail', id=id))


# API endpoints for charts
@app.route('/api/stats/monthly')
@login_required
def api_stats_monthly():
    monthly_data = []
    for i in range(5, -1, -1):
        date_start = datetime.now().replace(day=1) - timedelta(days=i*30)
        date_end = date_start + timedelta(days=30)
        count = Intervention.query.filter(
            Intervention.date_lancee >= date_start,
            Intervention.date_lancee < date_end
        ).count()
        monthly_data.append({
            'month': date_start.strftime('%b %Y'),
            'count': count
        })
    return jsonify(monthly_data)


@app.route('/api/stats/secteurs')
@login_required
def api_stats_secteurs():
    data = db.session.query(
        Secteur.name,
        db.func.count(Intervention.id)
    ).join(Intervention).group_by(Secteur.id).all()
    return jsonify([{'name': name, 'count': count} for name, count in data])


@app.route('/api/stats/types')
@login_required
def api_stats_types():
    data = db.session.query(
        TypeLancement.name,
        db.func.count(Intervention.id)
    ).join(Intervention).group_by(TypeLancement.id).all()
    return jsonify([{'name': name, 'count': count} for name, count in data])


@app.route('/api/stats/delais')
@login_required
def api_stats_delais():
    interventions = Intervention.query.filter(
        Intervention.date_executee.isnot(None),
        Intervention.date_limite.isnot(None)
    ).all()
    
    dans_delai = sum(1 for i in interventions if i.date_executee <= i.date_limite)
    hors_delai = len(interventions) - dans_delai
    
    return jsonify({
        'dans_delai': dans_delai,
        'hors_delai': hors_delai
    })


@app.route('/api/types/<int:famille_id>')
@login_required
def api_types_by_famille(famille_id):
    types = TypeLancement.query.filter_by(famille_id=famille_id).all()
    return jsonify([{'id': t.id, 'name': t.name} for t in types])


# Export routes
@app.route('/export/excel')
@login_required
def export_excel():
    query = Intervention.query
    
    # Apply filters from query params
    statut = request.args.get('statut', '')
    secteur_id = request.args.get('secteur', '')
    
    if statut:
        query = query.filter_by(statut=statut)
    if secteur_id:
        query = query.filter_by(secteur_id=secteur_id)
    
    interventions = query.all()
    
    data = []
    for i in interventions:
        data.append({
            'N° Intervention': i.numero_intervention,
            'N° Contrat': i.num_contrat or '',
            'N° Client': i.numero_client,
            'Nom Client': i.nom_client,
            'Adresse': i.adresse,
            'Secteur': i.secteur.name if i.secteur else '',
            'Type': i.type_lancement.name if i.type_lancement else '',
            'Statut': i.statut_display,
            'Date Lancée': i.date_lancee.strftime('%Y-%m-%d') if i.date_lancee else '',
            'Date Programmée': i.date_programmee.strftime('%Y-%m-%d') if i.date_programmee else '',
            'Date Exécutée': i.date_executee.strftime('%Y-%m-%d') if i.date_executee else '',
            'Date Limite': i.date_limite.strftime('%Y-%m-%d') if i.date_limite else '',
            'Délai (jours)': i.delai_traitement or '',
            'Respect Délai': i.respect_delai or ''
        })
    
    df = pd.DataFrame(data)
    output = io.BytesIO()
    df.to_excel(output, index=False, sheet_name='Interventions')
    output.seek(0)
    
    log_activity('Export Excel', details=f'{len(interventions)} interventions exportées')
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'interventions_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    )


@app.route('/export/csv')
@login_required
def export_csv():
    query = Intervention.query
    
    statut = request.args.get('statut', '')
    secteur_id = request.args.get('secteur', '')
    
    if statut:
        query = query.filter_by(statut=statut)
    if secteur_id:
        query = query.filter_by(secteur_id=secteur_id)
    
    interventions = query.all()
    
    data = []
    for i in interventions:
        data.append({
            'N° Intervention': i.numero_intervention,
            'N° Contrat': i.num_contrat or '',
            'N° Client': i.numero_client,
            'Nom Client': i.nom_client,
            'Adresse': i.adresse,
            'Secteur': i.secteur.name if i.secteur else '',
            'Type': i.type_lancement.name if i.type_lancement else '',
            'Statut': i.statut_display,
            'Date Lancée': i.date_lancee.strftime('%Y-%m-%d') if i.date_lancee else '',
            'Date Programmée': i.date_programmee.strftime('%Y-%m-%d') if i.date_programmee else '',
            'Date Exécutée': i.date_executee.strftime('%Y-%m-%d') if i.date_executee else '',
            'Date Limite': i.date_limite.strftime('%Y-%m-%d') if i.date_limite else '',
            'Délai (jours)': i.delai_traitement or '',
            'Respect Délai': i.respect_delai or ''
        })
    
    df = pd.DataFrame(data)
    output = io.BytesIO()
    df.to_csv(output, index=False)
    output.seek(0)
    
    log_activity('Export CSV', details=f'{len(interventions)} interventions exportées')
    
    return send_file(
        output,
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'interventions_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    )


@app.route('/export/pdf')
@login_required
def export_pdf():
    query = Intervention.query
    
    statut = request.args.get('statut', '')
    secteur_id = request.args.get('secteur', '')
    
    if statut:
        query = query.filter_by(statut=statut)
    if secteur_id:
        query = query.filter_by(secteur_id=secteur_id)
    
    interventions = query.all()
    
    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    elements = []
    
    # Title
    elements.append(Paragraph('Rapport des Interventions', styles['Title']))
    elements.append(Paragraph(f'Généré le {datetime.now().strftime("%d/%m/%Y à %H:%M")}', styles['Normal']))
    elements.append(Spacer(1, 20))
    
    # Table data
    table_data = [['N° Int.', 'Client', 'Secteur', 'Type', 'Statut', 'Date Lancée', 'Délai', 'Respect']]
    
    for i in interventions:
        table_data.append([
            i.numero_intervention,
            i.nom_client[:20] + '...' if len(i.nom_client) > 20 else i.nom_client,
            i.secteur.name if i.secteur else '',
            i.type_lancement.name[:15] + '...' if i.type_lancement and len(i.type_lancement.name) > 15 else (i.type_lancement.name if i.type_lancement else ''),
            i.statut_display,
            i.date_lancee.strftime('%d/%m/%Y') if i.date_lancee else '',
            str(i.delai_traitement) + 'j' if i.delai_traitement else '-',
            i.respect_delai or '-'
        ])
    
    table = Table(table_data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#007bff')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    
    elements.append(table)
    doc.build(elements)
    output.seek(0)
    
    log_activity('Export PDF', details=f'{len(interventions)} interventions exportées')
    
    return send_file(
        output,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'interventions_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    )


# User management (Manager only)
@app.route('/users')
@login_required
@role_required('manager')
def users_list():
    users = User.query.all()
    return render_template('users/list.html', users=users)


@app.route('/users/new', methods=['GET', 'POST'])
@login_required
@role_required('manager')
def user_new():
    if request.method == 'POST':
        user = User(
            username=request.form.get('username'),
            email=request.form.get('email'),
            full_name=request.form.get('full_name'),
            role=request.form.get('role')
        )
        user.set_password(request.form.get('password'))
        
        db.session.add(user)
        db.session.commit()
        
        log_activity('Création utilisateur', details=f'Utilisateur {user.username} créé')
        flash('Utilisateur créé avec succès!', 'success')
        return redirect(url_for('users_list'))
    
    return render_template('users/form.html', user=None, action='new')


@app.route('/users/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@role_required('manager')
def user_edit(id):
    user = User.query.get_or_404(id)
    
    if request.method == 'POST':
        user.username = request.form.get('username')
        user.email = request.form.get('email')
        user.full_name = request.form.get('full_name')
        user.role = request.form.get('role')
        user.is_active = 'is_active' in request.form
        
        if request.form.get('password'):
            user.set_password(request.form.get('password'))
        
        db.session.commit()
        log_activity('Modification utilisateur', details=f'Utilisateur {user.username} modifié')
        flash('Utilisateur mis à jour!', 'success')
        return redirect(url_for('users_list'))
    
    return render_template('users/form.html', user=user, action='edit')


@app.route('/users/<int:id>/toggle-active', methods=['POST'])
@login_required
@role_required('manager')
def user_toggle_active(id):
    user = User.query.get_or_404(id)
    user.is_active = not user.is_active
    db.session.commit()
    
    status = 'activé' if user.is_active else 'désactivé'
    log_activity('Changement statut utilisateur', details=f'Utilisateur {user.username} {status}')
    flash(f'Utilisateur {status}!', 'success')
    return redirect(url_for('users_list'))


# Initialize database with sample data
def init_db():
    with app.app_context():
        db.create_all()
        
        # Check if data already exists
        if User.query.first():
            return
        
        # Create admin/manager user
        admin = User(
            username='admin',
            email='admin@reclamations.ma',
            full_name='Administrateur Système',
            role='manager'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        
        # Create agent user
        agent = User(
            username='agent1',
            email='agent@reclamations.ma',
            full_name='Agent de Saisie',
            role='agent'
        )
        agent.set_password('agent123')
        db.session.add(agent)
        
        # Create technicien user
        tech = User(
            username='tech1',
            email='tech@reclamations.ma',
            full_name='Technicien Terrain',
            role='technicien'
        )
        tech.set_password('tech123')
        db.session.add(tech)
        
        # Create sectors
        secteurs = [
            ('S01', 'Secteur 1 - Centre Ville'),
            ('S02', 'Secteur 2 - Zone Industrielle'),
            ('S03', 'Secteur 3 - Quartier Résidentiel Nord'),
            ('S04', 'Secteur 4 - Quartier Résidentiel Sud'),
            ('S05', 'Secteur 5 - Périphérie Est'),
        ]
        for code, name in secteurs:
            db.session.add(Secteur(code=code, name=name))
        
        # Create families and types
        famille1 = FamilleLancement(code='CPT', name='Compteur Eau')
        db.session.add(famille1)
        db.session.flush()
        
        types1 = [
            ('CPT01', 'Vérifier compteur bloqué'),
            ('CPT02', 'Étalonner compteur'),
            ('CPT03', 'Remplacement compteur'),
            ('CPT04', 'Vérifier fuite après compteur'),
        ]
        for code, name in types1:
            db.session.add(TypeLancement(code=code, name=name, famille_id=famille1.id))
        
        famille2 = FamilleLancement(code='REC', name='Réclamations')
        db.session.add(famille2)
        db.session.flush()
        
        types2 = [
            ('REC01', 'Réclamation écrite'),
            ('REC02', 'Réclamation verbale'),
            ('REC03', 'Réclamation facturation'),
            ('REC04', 'Réclamation qualité eau'),
        ]
        for code, name in types2:
            db.session.add(TypeLancement(code=code, name=name, famille_id=famille2.id))
        
        famille3 = FamilleLancement(code='TRV', name='Travaux')
        db.session.add(famille3)
        db.session.flush()
        
        types3 = [
            ('TRV01', 'Nouveau branchement'),
            ('TRV02', 'Réparation fuite'),
            ('TRV03', 'Déplacement compteur'),
        ]
        for code, name in types3:
            db.session.add(TypeLancement(code=code, name=name, famille_id=famille3.id))
        
        db.session.commit()
        
        # Create sample interventions
        import random
        from datetime import timedelta
        
        secteurs_db = Secteur.query.all()
        types_db = TypeLancement.query.all()
        
        sample_clients = [
            ('C001234', 'Mohammed Alami', '123 Rue Hassan II'),
            ('C001235', 'Fatima Bennani', '45 Avenue Mohammed V'),
            ('C001236', 'Ahmed Tazi', '78 Boulevard Zerktouni'),
            ('C001237', 'Khadija Chraibi', '12 Rue Ibn Battouta'),
            ('C001238', 'Youssef Mansouri', '56 Avenue des FAR'),
            ('C001239', 'Aicha El Fassi', '89 Rue Moulay Ismail'),
            ('C001240', 'Omar Berrada', '34 Boulevard Anfa'),
            ('C001241', 'Salma Kettani', '67 Avenue Hassan I'),
        ]
        
        statuts = ['nouvelle', 'en_cours', 'executee']
        
        for i in range(30):
            num_client, nom_client, adresse = random.choice(sample_clients)
            secteur = random.choice(secteurs_db)
            type_l = random.choice(types_db)
            
            date_lancee = datetime.now() - timedelta(days=random.randint(1, 90))
            date_limite = date_lancee + timedelta(days=random.randint(5, 15))
            
            statut = random.choice(statuts)
            date_executee = None
            if statut == 'executee':
                date_executee = date_lancee + timedelta(days=random.randint(1, 20))
            
            intervention = Intervention(
                numero_intervention=f'INT-{datetime.now().year}-{(i+1):06d}',
                numero_client=num_client,
                nom_client=nom_client,
                adresse=f'{adresse}, {secteur.name}',
                secteur_id=secteur.id,
                type_lancement_id=type_l.id,
                statut=statut,
                date_lancee=date_lancee,
                date_programmee=date_lancee + timedelta(days=2),
                date_executee=date_executee,
                date_limite=date_limite,
                created_by_id=1
            )
            db.session.add(intervention)
        
        db.session.commit()
        print("Database initialized with sample data!")


if __name__ == '__main__':
    # On initialise la base de données une seule fois au lancement
    with app.app_context():
        db.create_all()
        # On n'appelle init_db() que si nécessaire ou on le laisse tel quel
        init_db() 
    
    # Lancement du serveur sur toutes les interfaces (0.0.0.0)
    # On désactive debug=True pour les tests réseau car cela peut causer des problèmes de socket
    app.run(host='0.0.0.0', port=12000, debug=False)
from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), nullable=False, default='agent')  # agent, manager, technicien
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    interventions_assigned = db.relationship('Intervention', foreign_keys='Intervention.assigned_to_id', backref='assigned_to', lazy='dynamic')
    interventions_created = db.relationship('Intervention', foreign_keys='Intervention.created_by_id', backref='created_by', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    @property
    def role_display(self):
        roles = {
            'agent': 'Agent de Saisie',
            'manager': 'Manager / Chef de Cellule',
            'technicien': 'Technicien'
        }
        return roles.get(self.role, self.role)


class Secteur(db.Model):
    __tablename__ = 'secteurs'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    interventions = db.relationship('Intervention', backref='secteur', lazy='dynamic')


class FamilleLancement(db.Model):
    __tablename__ = 'familles_lancement'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    types = db.relationship('TypeLancement', backref='famille', lazy='dynamic')


class TypeLancement(db.Model):
    __tablename__ = 'types_lancement'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    famille_id = db.Column(db.Integer, db.ForeignKey('familles_lancement.id'), nullable=False)
    interventions = db.relationship('Intervention', backref='type_lancement', lazy='dynamic')


class Intervention(db.Model):
    __tablename__ = 'interventions'
    
    id = db.Column(db.Integer, primary_key=True)
    numero_intervention = db.Column(db.String(50), unique=True, nullable=False)
    
    # Contract
    num_contrat = db.Column(db.String(50), nullable=True)

    # Client information
    numero_client = db.Column(db.String(50), nullable=False)
    nom_client = db.Column(db.String(150), nullable=False)
    adresse = db.Column(db.String(300), nullable=False)
    
    # Location
    secteur_id = db.Column(db.Integer, db.ForeignKey('secteurs.id'), nullable=False)
    
    # Categorization
    type_lancement_id = db.Column(db.Integer, db.ForeignKey('types_lancement.id'), nullable=False)
    
    # Status
    statut = db.Column(db.String(30), nullable=False, default='nouvelle')  # nouvelle, en_cours, executee
    
    # Timestamps
    date_lancee = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    date_programmee = db.Column(db.DateTime, nullable=True)
    date_executee = db.Column(db.DateTime, nullable=True)
    date_limite = db.Column(db.DateTime, nullable=True)
    
    # Actor/Assignment
    entite_charge = db.Column(db.String(150), default='15CE C-DEV. CELLULE ENQUETES')
    assigned_to_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Notes
    notes = db.Column(db.Text, nullable=True)
    
    # Timestamps for audit
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def delai_traitement(self):
        """Calcule le délai de traitement en jours"""
        if self.date_executee and self.date_lancee:
            delta = self.date_executee - self.date_lancee
            return delta.days
        return None
    
    @property
    def respect_delai(self):
        """Vérifie si le délai a été respecté"""
        if self.date_executee and self.date_limite:
            return "OUI" if self.date_executee <= self.date_limite else "NON"
        return None
    
    @property
    def statut_display(self):
        statuts = {
            'nouvelle': 'Nouvelle',
            'en_cours': 'En cours',
            'executee': 'Exécutée'
        }
        return statuts.get(self.statut, self.statut)
    
    @property
    def statut_color(self):
        colors = {
            'nouvelle': 'primary',
            'en_cours': 'warning',
            'executee': 'success'
        }
        return colors.get(self.statut, 'secondary')
    
    def mark_as_executed(self):
        """Marque l'intervention comme exécutée avec horodatage automatique"""
        self.statut = 'executee'
        self.date_executee = datetime.utcnow()


class ActivityLog(db.Model):
    __tablename__ = 'activity_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    intervention_id = db.Column(db.Integer, db.ForeignKey('interventions.id'), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='activities')
    intervention = db.relationship('Intervention', backref='activities')

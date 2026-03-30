// GRC - Gestion des Réclamations Clientèle
// Main JavaScript Application

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltipTriggerList.forEach(el => new bootstrap.Tooltip(el));

    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            bsAlert.close();
        }, 5000);
    });

    // Confirm dangerous actions
    document.querySelectorAll('[data-confirm]').forEach(el => {
        el.addEventListener('click', function(e) {
            if (!confirm(this.dataset.confirm || 'Êtes-vous sûr?')) {
                e.preventDefault();
            }
        });
    });

    // Form validation
    document.querySelectorAll('form').forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!form.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });

    // Dynamic type selection based on family
    const familleSelect = document.getElementById('famille_id');
    const typeSelect = document.getElementById('type_lancement_id');
    
    if (familleSelect && typeSelect) {
        familleSelect.addEventListener('change', function() {
            const familleId = this.value;
            
            if (!familleId) {
                typeSelect.innerHTML = '<option value="">-- Sélectionner d\'abord une famille --</option>';
                return;
            }
            
            typeSelect.disabled = true;
            
            fetch(`/api/types/${familleId}`)
                .then(response => response.json())
                .then(types => {
                    typeSelect.innerHTML = '<option value="">-- Sélectionner un type --</option>';
                    types.forEach(type => {
                        const option = document.createElement('option');
                        option.value = type.id;
                        option.textContent = type.name;
                        typeSelect.appendChild(option);
                    });
                    typeSelect.disabled = false;
                })
                .catch(error => {
                    console.error('Error loading types:', error);
                    typeSelect.disabled = false;
                });
        });
    }

    // Search functionality with debounce
    const searchInput = document.querySelector('input[name="search"]');
    if (searchInput) {
        let searchTimeout;
        searchInput.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                // Auto-submit search after 500ms of no typing
                // Uncomment if you want auto-search
                // this.form.submit();
            }, 500);
        });
    }

    // Date range validation
    const dateFrom = document.querySelector('input[name="date_from"]');
    const dateTo = document.querySelector('input[name="date_to"]');
    
    if (dateFrom && dateTo) {
        dateFrom.addEventListener('change', function() {
            dateTo.min = this.value;
        });
        
        dateTo.addEventListener('change', function() {
            dateFrom.max = this.value;
        });
    }

    // Status update via AJAX (for Kanban drag-drop)
    window.updateInterventionStatus = function(interventionId, newStatus) {
        return fetch(`/interventions/${interventionId}/update-status`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ statut: newStatus })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showNotification('Statut mis à jour avec succès', 'success');
            }
            return data;
        })
        .catch(error => {
            console.error('Error updating status:', error);
            showNotification('Erreur lors de la mise à jour', 'danger');
            throw error;
        });
    };

    // Show notification toast
    window.showNotification = function(message, type = 'info') {
        const toastContainer = document.getElementById('toast-container') || createToastContainer();
        
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type} border-0`;
        toast.setAttribute('role', 'alert');
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">${message}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        
        toastContainer.appendChild(toast);
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
        
        toast.addEventListener('hidden.bs.toast', () => toast.remove());
    };

    function createToastContainer() {
        const container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        document.body.appendChild(container);
        return container;
    }

    // Export buttons loading state
    document.querySelectorAll('a[href*="export"]').forEach(btn => {
        btn.addEventListener('click', function() {
            const originalText = this.innerHTML;
            this.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Export...';
            this.classList.add('disabled');
            
            setTimeout(() => {
                this.innerHTML = originalText;
                this.classList.remove('disabled');
            }, 3000);
        });
    });

    // Print functionality
    window.printPage = function() {
        window.print();
    };

    // Keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl+N: New intervention (if allowed)
        if (e.ctrlKey && e.key === 'n') {
            const newBtn = document.querySelector('a[href*="intervention_new"]');
            if (newBtn) {
                e.preventDefault();
                newBtn.click();
            }
        }
        
        // Ctrl+F: Focus search
        if (e.ctrlKey && e.key === 'f') {
            const searchInput = document.querySelector('input[name="search"]');
            if (searchInput) {
                e.preventDefault();
                searchInput.focus();
            }
        }
        
        // Escape: Close modals
        if (e.key === 'Escape') {
            const modals = document.querySelectorAll('.modal.show');
            modals.forEach(modal => {
                const bsModal = bootstrap.Modal.getInstance(modal);
                if (bsModal) bsModal.hide();
            });
        }
    });

    // Table row click to navigate
    document.querySelectorAll('table tbody tr[data-href]').forEach(row => {
        row.style.cursor = 'pointer';
        row.addEventListener('click', function() {
            window.location = this.dataset.href;
        });
    });

    // Chart color palette
    window.chartColors = {
        primary: '#0d6efd',
        success: '#198754',
        warning: '#ffc107',
        danger: '#dc3545',
        info: '#0dcaf0',
        secondary: '#6c757d',
        purple: '#6f42c1',
        pink: '#d63384'
    };

    // Format numbers with thousand separators
    window.formatNumber = function(num) {
        return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
    };

    // Format date for display
    window.formatDate = function(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('fr-FR', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric'
        });
    };

    console.log('GRC Application initialized');
});

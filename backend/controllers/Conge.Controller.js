const Conge    = require('../models/Conge.Model');
const Employee = require('../models/employee.Model');

// ── GET /api/conges/my ────────────────────────────────────────
exports.getMesConges = async (req, res) => {
  try {
    const employee = await Employee.findOne({ utilisateur: req.user.id });
    if (!employee) return res.status(404).json({ message: 'Employé non trouvé' });

    const conges = await Conge.find({ employeeId: employee._id })
      .sort({ createdAt: -1 });
    res.json({ success: true, data: conges });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

// ── GET /api/conges/all ───────────────────────────────────────
exports.getAllConges = async (req, res) => {
  try {
    const conges = await Conge.find()
      .populate({ path: 'employeeId', populate: { path: 'utilisateur', select: 'nom prenom email imageProfile' } })
      .populate('validePar', 'nom prenom')
      .sort({ createdAt: -1 });
    res.json({ success: true, data: conges });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

// ── GET /api/conges/stats ─────────────────────────────────────
exports.getStatsEmploye = async (req, res) => {
  try {
    const employee = await Employee.findOne({ utilisateur: req.user.id });
    if (!employee) return res.status(404).json({ message: 'Employé non trouvé' });

    const anneeActuelle = new Date().getFullYear();
    const conges = await Conge.find({
      employeeId: employee._id,
      createdAt:  { $gte: new Date(`${anneeActuelle}-01-01`) }
    });

    res.json({
      success: true,
      data: {
        nb_absences:         conges.filter(c => c.type === 'absence').length,
        nb_retards:          conges.filter(c => c.type === 'retard').length,
        jours_absence_total: conges.filter(c => c.type !== 'retard').reduce((a, c) => a + (c.dureeJours || 0), 0),
        faute_disciplinaire: conges.some(c => !c.justifie && c.type === 'absence')
      }
    });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

// ── POST /api/conges/create ───────────────────────────────────
// absence / retard → admin ou manager uniquement
// conge_paye / maladie / etc → employé lui-même
exports.createConge = async (req, res) => {
  try {
    const TYPES_ADMIN = ['absence', 'retard'];
    const role = req.user.role?.toLowerCase();

    if (TYPES_ADMIN.includes(req.body.type) && role === 'employee') {
      // Double vérification en BDD au cas où le token est ancien
      const Manager = require('../models/manager.Model');
      const isManager = await Manager.findOne({ utilisateur: req.user.id });
      if (!isManager) {
        return res.status(403).json({
          message: 'Seul un admin ou manager peut enregistrer une absence ou un retard.'
        });
      }
    }

    // Admin/manager passent employeeId (userId) dans le body → on cherche l'Employee
    // Employé → on récupère son propre profil
    let employeeId = req.body.employeeId;
    if (employeeId) {
      // employeeId peut être un userId → chercher l'Employee correspondant
      const emp = await Employee.findOne({ utilisateur: employeeId });
      if (emp) employeeId = emp._id;
    } else {
      const employee = await Employee.findOne({ utilisateur: req.user.id });
      if (!employee) return res.status(404).json({ message: 'Employé non trouvé' });
      employeeId = employee._id;
    }

    // Vérification solde congés si type conge_paye
    if (req.body.type === 'conge_paye') {
      const annee = new Date().getFullYear();

      // Calculer la durée demandée
      const dateDebut  = new Date(req.body.dateDebut);
      const dateFin    = new Date(req.body.dateFin);
      const joursDemandesRaw = Math.ceil((dateFin - dateDebut) / (1000 * 60 * 60 * 24)) + 1;
      const joursDemandes     = joursDemandesRaw > 0 ? joursDemandesRaw : 1;

      // Calculer le solde disponible
      const congesPris = await Conge.find({
        employeeId,
        type:      'conge_paye',
        statut:    'Accepté',
        dateDebut: { $gte: new Date(`${annee}-01-01`) }
      });
      const joursPris  = congesPris.reduce((sum, c) => sum + (c.dureeJours || 0), 0);
      const solde      = Math.max(0, 18 - joursPris);

      if (joursDemandesRaw > solde) {
        return res.status(400).json({
          success: false,
          message: `Solde insuffisant. Vous avez ${solde} jour(s) disponible(s) mais vous demandez ${joursDemandesRaw} jour(s).`
        });
      }
    }

    const conge = new Conge({ ...req.body, employeeId });
    await conge.save();
    res.status(201).json({ success: true, data: conge });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

// ── PUT /api/conges/valider/:id ───────────────────────────────
exports.validerConge = async (req, res) => {
  try {
    const { statut, commentaireRH } = req.body;
    const conge = await Conge.findByIdAndUpdate(
      req.params.id,
      { statut, commentaireRH, validePar: req.user.id, dateValidation: new Date() },
      { returnDocument: 'after' }
    );
    if (!conge) return res.status(404).json({ message: 'Congé non trouvé' });
    res.json({ success: true, data: conge });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

// ── DELETE /api/conges/delete/:id ─────────────────────────────
exports.deleteConge = async (req, res) => {
  try {
    await Conge.findByIdAndDelete(req.params.id);
    res.json({ success: true, message: 'Congé supprimé' });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

// ── GET /api/conges/solde ─────────────────────────────────────
// Calcul temps réel du solde congés (18 - jours pris cette année)
exports.getSoldeConges = async (req, res) => {
  try {
    const employee = await Employee.findOne({ utilisateur: req.user.id });
    if (!employee) return res.status(404).json({ message: 'Employé non trouvé' });

    const annee = new Date().getFullYear();
    const congesPris = await Conge.find({
      employeeId: employee._id,
      type:       'conge_paye',
      statut:     'Accepté',
      dateDebut:  { $gte: new Date(`${annee}-01-01`) }
    });
    const joursPris = congesPris.reduce((sum, c) => sum + (c.dureeJours || 0), 0);
    const solde     = Math.max(0, 18 - joursPris);

    res.json({ success: true, solde, joursPris, droitAnnuel: 18 });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

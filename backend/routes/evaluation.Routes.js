const express    = require('express');
const router     = express.Router();
const ctrl       = require('../controllers/Evaluation.Controller');
const { protect, authorize } = require('../midellware/auth');

// Manager évalue un employé
router.put('/employe/:userId',  protect, authorize('manager', 'admin', 'superadmin'), ctrl.evaluerEmploye);

// Admin/SuperAdmin évalue un manager
router.put('/manager/:userId',  protect, authorize('admin', 'superadmin'), ctrl.evaluerManager);

// Manager voit ses employés
router.get('/mes-employes',     protect, authorize('manager', 'admin', 'superadmin'), ctrl.getMesEmployes);

// Admin voit les managers
router.get('/managers',         protect, authorize('admin', 'superadmin'), ctrl.getManagers);

module.exports = router;

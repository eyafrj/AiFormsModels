// routes/autorisation.route.js
const express = require('express');
const router = express.Router();
const autorisationController = require('../controllers/Autorisation.Controller');
const authMiddleware = require('../midellware/auth').protect;
const authorize     = require('../midellware/auth').authorize;

// POST /api/autorisation/demander
router.post('/demander',          authMiddleware,                        autorisationController.demanderAutorisation);

// GET /api/autorisation/solde-conges
router.get('/solde-conges',       authMiddleware,                        autorisationController.getSoldeConges);

// GET /api/autorisation/mes-demandes
router.get('/mes-demandes',       authMiddleware,                        autorisationController.getMesDemandes);

// GET /api/autorisation/admin/toutes  (admin + superadmin)
router.get('/admin/toutes',          authMiddleware, authorize('admin', 'superadmin'), autorisationController.getToutesDemandesAdmin);

// PUT admin actions (admin + superadmin)
router.put('/admin/debloquer/:id',   authMiddleware, authorize('admin', 'superadmin'), autorisationController.debloquerAutorisation);
router.put('/admin/archiver/:id',    authMiddleware, authorize('admin', 'superadmin'), autorisationController.archiverAutorisation);
router.put('/admin/marquer-vue/:id', authMiddleware, authorize('admin', 'superadmin'), autorisationController.marquerVue);
router.put('/admin/confirmer/:id',   authMiddleware, authorize('admin', 'superadmin'), autorisationController.confirmerAutorisation);

// GET /api/autorisation/:id
router.get('/:id',                authMiddleware,                        autorisationController.getAutorisationById);

module.exports = router;
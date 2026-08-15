const express = require('express');
const router  = express.Router();
const ctrl    = require('../controllers/Enquete.Controller');
const { protect, authorize } = require('../midellware/auth');

// Admin/SuperAdmin — gestion complète
router.get('/meta/departements',  protect, authorize('admin', 'superadmin'), ctrl.getDepartementsServices);
router.get('/meta/postes',        protect, authorize('admin', 'superadmin'), ctrl.getPostes);
router.get('/stats',              protect, authorize('admin', 'superadmin', 'manager'), ctrl.getStats);
router.get('/export-excel',       protect, authorize('admin', 'superadmin', 'manager'), ctrl.exporterExcel);
router.post('/',                protect, authorize('admin', 'superadmin'), ctrl.creerEnquete);
router.get('/',                 protect, authorize('admin', 'superadmin', 'manager'), ctrl.getToutesEnquetes);
router.get('/actives',          protect,                                   ctrl.getEnquetesActives);
router.get('/:id',              protect,                                   ctrl.getEnqueteById);
router.put('/:id',              protect, authorize('admin', 'superadmin'), ctrl.modifierEnquete);
router.put('/:id/publier',      protect, authorize('admin', 'superadmin', 'manager'), ctrl.publierEnquete);
router.put('/:id/terminer',     protect, authorize('admin', 'superadmin', 'manager'), ctrl.terminerEnquete);
router.delete('/:id',           protect, authorize('admin', 'superadmin'), ctrl.supprimerEnquete);

module.exports = router;

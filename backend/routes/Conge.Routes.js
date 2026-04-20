const express = require('express');
const router  = express.Router();
const ctrl    = require('../controllers/Conge.Controller');
const verifyToken = require('../midellware/auth').protect;
const isAdminOrManager = require('../midellware/auth').authorize('admin', 'manager', 'superadmin');

router.get   ('/my',           verifyToken,                  ctrl.getMesConges);
router.get   ('/solde',        verifyToken,                  ctrl.getSoldeConges);
router.get   ('/stats',        verifyToken,                  ctrl.getStatsEmploye);
router.get   ('/all',          verifyToken, isAdminOrManager, ctrl.getAllConges);
router.post  ('/create',       verifyToken,                  ctrl.createConge);
router.put   ('/valider/:id',  verifyToken, isAdminOrManager, ctrl.validerConge);
router.delete('/delete/:id',   verifyToken, isAdminOrManager, ctrl.deleteConge);

module.exports = router;
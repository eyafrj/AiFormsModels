const express = require('express');
const router  = express.Router();
const ctrl    = require('../controllers/Reponse.Controller');
const { protect, authorize } = require('../midellware/auth');

router.post('/soumettre',                    protect, ctrl.soumettre);
router.get('/all',                           protect, authorize('admin', 'superadmin', 'manager'), ctrl.getAllReponses);
router.get('/mes-reponses',                  protect, ctrl.getMesReponses);
router.get('/benchmark/:enqueteId',          protect, authorize('admin', 'superadmin', 'manager'), ctrl.getBenchmark);
router.get('/deja-repondu/:enqueteId',       protect, ctrl.dejaRepondu);
router.get('/enquete/:enqueteId',            protect, authorize('admin', 'superadmin', 'manager'), ctrl.getReponsesEnquete);
router.post('/recalculer/:reponseId',        protect, authorize('admin', 'superadmin', 'manager'), ctrl.recalculerScores);

module.exports = router;

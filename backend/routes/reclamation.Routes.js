// routes/reclamation.route.js
const express = require('express');
const router  = express.Router();
const reclamationController = require('../controllers/Reclamation.Controller');
const authMiddleware = require('../midellware/auth').protect;

// POST /api/reclamations/soumettre
router.post('/soumettre', authMiddleware, reclamationController.soumettre);

// GET /api/reclamations/mes-reclamations
router.get('/mes-reclamations', authMiddleware, reclamationController.getMesReclamations);

// GET /api/reclamations/toutes  (RH/manager)
router.get('/toutes', authMiddleware, reclamationController.getToutes);

// PUT /api/reclamations/traiter/:id  (RH/manager)
router.put('/traiter/:id', authMiddleware, reclamationController.traiter);

module.exports = router;
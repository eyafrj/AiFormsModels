// routes/reclamation.route.js
const express = require('express');
const router  = express.Router();
const reclamationController = require('../controllers/Reclamation.Controller');
const authMiddleware = require('../midellware/auth').protect;

// POST /api/reclamation/soumettre
router.post('/soumettre', authMiddleware, reclamationController.soumettre);

// GET /api/reclamation/mes-reclamations
router.get('/mes-reclamations', authMiddleware, reclamationController.getMesReclamations);

module.exports = router;
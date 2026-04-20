const express = require('express');
const router = express.Router();
const roleController = require('../controllers/role.Controller');
const { protect, authorize } = require('../midellware/auth');

router.post('/createRole', protect, authorize('superadmin'), roleController.createRole);
router.post('/assignRole', protect, authorize('superadmin', 'admin'), roleController.assignRole);

router.get('/all', protect, roleController.getAllRoles);

router.put('/update/:id', protect, authorize('superadmin'), roleController.updateRole);
router.delete('/delete/:id', protect, authorize('superadmin'), roleController.deleteRole);

console.log("Role routes loaded");
module.exports = router;
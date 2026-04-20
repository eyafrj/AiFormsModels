const express = require('express');
const router = express.Router();
const { protect, authorize } = require('../midellware/auth');
const {
  getNotifications,
  markAsRead,
  markAllAsRead,
  deleteNotification
} = require('../controllers/notification.Controller');

// GET toutes les notifications (admin + superadmin)
router.get('/', protect, authorize('admin', 'superadmin'), getNotifications);

router.put('/:id/read', protect, authorize('admin', 'superadmin'), markAsRead);

router.put('/mark-all-read', protect, authorize('admin', 'superadmin'), markAllAsRead);

router.delete('/:id', protect, authorize('admin', 'superadmin'), deleteNotification);

module.exports = router;
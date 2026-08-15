// controllers/notification.Controller.js
const Notification = require('../models/notification.Model');

// ─── Créer une notification (usage interne) ──────────────────────────────────
const createNotification = async ({ type, title, message, triggeredBy, metadata }) => {
  try {
    console.log('➡️ createNotification appelé avec:', { type, title, triggeredBy });
    const notif = await Notification.create({ type, title, message, triggeredBy, metadata });
    console.log('✅ Notification sauvegardée en base:', notif._id);
    return notif;
  } catch (err) {
    console.error('❌ Erreur création notification:', err.message);
    console.error('❌ Détail complet:', err);
  }
};

// ─── GET /api/notifications  ─────────────────────────────────────────────────
const getNotifications = async (req, res) => {
  try {
    const notifications = await Notification.find()
      .populate('triggeredBy', 'nom prenom email')
      .sort({ createdAt: -1 })
      .limit(50);

    const unreadCount = await Notification.countDocuments({ isRead: false });

    res.status(200).json({
      success: true,
      unreadCount,
      data: notifications
    });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

// ─── PUT /api/notifications/:id/read  ────────────────────────────────────────
const markAsRead = async (req, res) => {
  try {
    const notification = await Notification.findByIdAndUpdate(
      req.params.id,
      { isRead: true },
      { returnDocument: 'after' }
    );

    if (!notification) {
      return res.status(404).json({ success: false, message: 'Notification introuvable' });
    }

    res.status(200).json({ success: true, data: notification });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

// ─── PUT /api/notifications/mark-all-read  ───────────────────────────────────
const markAllAsRead = async (req, res) => {
  try {
    await Notification.updateMany({ isRead: false }, { isRead: true });
    res.status(200).json({ success: true, message: 'Toutes les notifications marquées comme lues' });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

// ─── DELETE /api/notifications/:id  ──────────────────────────────────────────
const deleteNotification = async (req, res) => {
  try {
    const notification = await Notification.findByIdAndDelete(req.params.id);

    if (!notification) {
      return res.status(404).json({ success: false, message: 'Notification introuvable' });
    }

    res.status(200).json({ success: true, message: 'Notification supprimée' });
  } catch (err) {
    res.status(500).json({ success: false, message: err.message });
  }
};

module.exports = {
  createNotification,
  getNotifications,
  markAsRead,
  markAllAsRead,
  deleteNotification
};
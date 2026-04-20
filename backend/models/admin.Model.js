const mongoose = require('mongoose');
const Schema = mongoose.Schema;
const adminSchema = new Schema({
    utilisateur: {type: mongoose.Schema.Types.ObjectId, ref:'User', required : true}
    
})
module.exports = mongoose.model('Admin', adminSchema);
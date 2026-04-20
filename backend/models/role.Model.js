const mongoose = require('mongoose');
const Schema = mongoose.Schema; 
const roleSchema = new Schema({
    nom: {
        type: String,
    },
    description: {
        type:String
    }
})
module.exports = mongoose.model('Role', roleSchema);
   
const mongoose = require('mongoose');
const Schema = mongoose.Schema;

const userSchema = new Schema({
  role: { type: Schema.Types.ObjectId, ref: 'Role', default: null },
  nom: {
    type: String,
    required: true,
    
  },
   prenom: {
    type: String,
    required: true,
    
  },
  imageProfile:
  {
    type: String
    //required: true,

  },
  password: {
    type: String,
    required: true
  },
    email: {
        type:String,
        required:true,
        unique:true
    },
    adresse:{
        type:String,
        required:true
    },
    phone:{
        type:Number,
        required:true
    },
    dateDeCreation: {
        type: Date,
        default: Date.now
    },
    resetPasswordToken: {
    type: String,
    default: null
    },
    resetTokenExpiry: {
    type: Date,
    default: null
},

    isActive:{
        type:Boolean,
        default:false
    },
googleId: {
  type: String,
  default: null
},
   
  




});
module.exports = mongoose.model('User', userSchema);
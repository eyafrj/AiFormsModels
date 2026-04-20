const mongoose = require('mongoose');
const express=require('express');
require('dotenv').config();
const app=require('./app')

// connexion mongoDB
mongoose.connect(process.env.MONGO_URI).then(()=> console.log('connexion reussi'))
.catch((err)=> console.log('connexion refuse'))

const port= process.env.PORT || 3500

app.listen(port, ()=>{
    console.log(`rani 5demt 3al port ${port}`)
})
const mongoose = require("mongoose");

const userSchema = new mongoose.Schema({
  nome: { 
    type: String, 
    required: true 
  },
  email: { 
    type: String, 
    required: true, 
    unique: true,    //indice unico per database
    lowercase: true 
  },
  passwordHash: { 
    type: String, 
    required: true 
  },
  ruolo: {
    type: String,
    enum: ["cliente", "operatore", "admin"],
    default: "cliente",
  },
  azienda: { 
    type: String 
  },
}, { 
    timestamps: true 
});

const User = mongoose.model("User", userSchema);
module.exports = User;
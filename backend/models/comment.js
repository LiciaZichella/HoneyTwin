const mongoose= require('mongoose');

const commentSchema = new mongoose.Schema(
  {
    ticket: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Ticket",
      required: true,
    },
    autore: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "User",
      required: true,
    },
    testo: {
      type: String,
      required: true,
    },
    interno: {    //interno:false -> chat pubblica, true -> nota interna (solo operatori e admin)
      type: Boolean,
      default: false,
    },
  },
  { timestamps: true }
);

const Comment = mongoose.model("Comment", commentSchema);
module.exports = Comment;

/* =============================== */
/* 🔥 BACKEND BASED SYSTEM */
/* =============================== */

const telegram = localStorage.getItem("telegram");

if(!telegram){
  alert("Please login first");
  window.location.href = "index.html";
}

/* =============================== */
/* 🔥 LOAD USER DATA FROM SERVER */
/* =============================== */

async function loadUser(){

  try{

    let res = await fetch(`/user/${telegram}`);
    let data = await res.json();

    if(data.error){
      alert("User not found");
      return;
    }

    /* UPDATE UI */
    document.getElementById("wallet").textContent =
      data.wallet.toFixed(2);

    document.getElementById("speedDisplay").textContent =
      data.speed.toFixed(2);

    let dailyEl = document.getElementById("dailyIncome");
    if(dailyEl){
      dailyEl.textContent = data.daily.toFixed(2);
    }

  } catch(err){
    console.log("Server error", err);
  }
}

/* AUTO REFRESH (REAL-TIME FEEL) */
setInterval(loadUser, 3000);
loadUser();


/* =============================== */
/* 🔥 CLAIM SYSTEM (SERVER) */
/* =============================== */

async function claim(){

  try{

    let res = await fetch("/claim", {
      method: "POST",
      headers: {
        "Content-Type":"application/json"
      },
      body: JSON.stringify({
        telegram: telegram
      })
    });

    let data = await res.json();

    alert(`₹${data.claimed} claimed successfully`);

    loadUser();

  } catch(err){
    console.log(err);
  }
}


/* =============================== */
/* 🔥 BOOST MODAL */
/* =============================== */

function openModal(){
  document.getElementById("boostPopup").style.display = "flex";
}

function closeModal(){
  document.getElementById("boostPopup").style.display = "none";
}

/* CLICK OUTSIDE CLOSE */
document.getElementById("boostPopup").addEventListener("click", function(e){
  if(e.target.id === "boostPopup"){
    closeModal();
  }
});


/* =============================== */
/* 🔥 BOOST LIVE UPDATE */
/* =============================== */

window.addEventListener("boostUpdated", () => {
  loadUser(); // 🔥 instantly refresh after payment
});

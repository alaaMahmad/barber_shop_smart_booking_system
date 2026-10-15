document.addEventListener("DOMContentLoaded", function () {
  // AI chatbot widget interactivity
  const toggleBtn = document.getElementById("chatbot-toggle-btn");
  const chatWindow = document.getElementById("chatbot-window");
  const closeBtn = document.getElementById("chatbot-close-btn");
  const sendBtn = document.getElementById("chatbot-send-btn");
  const inputField = document.getElementById("chatbot-input");
  const messagesArea = document.getElementById("chatbot-messages");

  if (toggleBtn && chatWindow) {
    toggleBtn.addEventListener("click", function () {
      chatWindow.classList.toggle("d-none");
      if (!chatWindow.classList.contains("d-none")) {
        inputField.focus();
      }
    });

    closeBtn.addEventListener("click", function () {
      chatWindow.classList.add("d-none");
    });

    function sendMessage() {
      const userText = inputField.value.trim();
      if (!userText) return;

      const userDiv = document.createElement("div");
      userDiv.innerHTML = `<strong class="text-info">You:</strong> ${escapeHtml(userText)}`;
      messagesArea.appendChild(userDiv);
      inputField.value = "";
      messagesArea.scrollTop = messagesArea.scrollHeight;

      fetch(`/ajax/chatbot/query/?q=${encodeURIComponent(userText)}`)
        .then((response) => response.json())
        .then((data) => {
          const aiDiv = document.createElement("div");
          aiDiv.innerHTML = `<strong class="barber-title text-warning">AI:</strong> ${escapeHtml(data.reply)}`;
          messagesArea.appendChild(aiDiv);
          messagesArea.scrollTop = messagesArea.scrollHeight;
        })
        .catch((error) => {
          console.error("Chatbot Error:", error);
          const errDiv = document.createElement("div");
          errDiv.innerHTML = `<strong class="text-danger">AI:</strong> Sorry, I am having trouble responding right now.`;
          messagesArea.appendChild(errDiv);
          messagesArea.scrollTop = messagesArea.scrollHeight;
        });
    }

    if (sendBtn) {
      sendBtn.addEventListener("click", sendMessage);
    }

    if (inputField) {
      inputField.addEventListener("keypress", function (e) {
        if (e.key === "Enter") {
          sendMessage();
        }
      });
    }
  }

  // Barber exception dynamic slots ajax loading
  const exceptionDateInput = document.getElementById("exception-date");
  if (exceptionDateInput) {
    exceptionDateInput.addEventListener("change", function () {
      const selectedDate = this.value;
      const startTimeSelect = document.getElementById("start-time-select");
      const endTimeSelect = document.getElementById("end-time-select");

      if (!selectedDate) return;

      startTimeSelect.innerHTML = '<option value="">Loading slots...</option>';
      endTimeSelect.innerHTML = '<option value="">Loading slots...</option>';

      fetch(`/ajax/barber/exception-slots/?date=${selectedDate}`)
        .then((response) => response.json())
        .then((data) => {
          startTimeSelect.innerHTML =
            '<option value="">Select start time...</option>';
          data.start_slots.forEach((slot) => {
            const opt = document.createElement("option");
            opt.value = slot.value;
            opt.textContent = slot.display;
            startTimeSelect.appendChild(opt);
          });

          endTimeSelect.innerHTML =
            '<option value="">Select end time...</option>';
          data.end_slots.forEach((slot) => {
            const opt = document.createElement("option");
            opt.value = slot.value;
            opt.textContent = slot.display;
            endTimeSelect.appendChild(opt);
          });
        })
        .catch((error) => {
          console.error("Error fetching slots:", error);
          startTimeSelect.innerHTML =
            '<option value="">Error loading slots</option>';
          endTimeSelect.innerHTML =
            '<option value="">Error loading slots</option>';
        });
    });
  }

  // HTML escape utility
  function escapeHtml(text) {
    const map = {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#039;",
    };
    return text.replace(/[&<>"']/g, function (m) {
      return map[m];
    });
  }
});

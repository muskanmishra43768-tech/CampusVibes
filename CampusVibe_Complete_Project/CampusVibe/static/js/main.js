/* =========================================
   CAMPUSVIBE - MAIN JAVASCRIPT
========================================= */

document.addEventListener("DOMContentLoaded", function () {

    // MOBILE NAVIGATION
    const menuToggle = document.querySelector(".menu-toggle");
    const navLinks = document.querySelector(".nav-links");

    if (menuToggle && navLinks) {
        menuToggle.addEventListener("click", function () {
            navLinks.classList.toggle("show");
        });
    }

    // CLOSE MOBILE MENU AFTER CLICKING A LINK
    if (navLinks) {
        const links = navLinks.querySelectorAll("a");

        links.forEach(function (link) {
            link.addEventListener("click", function () {
                navLinks.classList.remove("show");
            });
        });
    }

    // AUTO DISMISS FLASH MESSAGES
    const flashMessages = document.querySelectorAll(".flash");

    flashMessages.forEach(function (message) {
        setTimeout(function () {
            message.style.transition = "opacity 0.5s ease";
            message.style.opacity = "0";

            setTimeout(function () {
                message.remove();
            }, 500);

        }, 5000);
    });

    // CONFIRM EVENT DELETION
    const deleteForms = document.querySelectorAll(
        'form[onsubmit*="confirm"]'
    );

    deleteForms.forEach(function (form) {
        form.addEventListener("submit", function (event) {
            const confirmed = confirm(
                "Are you sure you want to delete this event?"
            );

            if (!confirmed) {
                event.preventDefault();
            }
        });
    });

    // PREVENT MULTIPLE FORM SUBMISSIONS
    const forms = document.querySelectorAll(
        "form:not([onsubmit])"
    );

    forms.forEach(function (form) {
        form.addEventListener("submit", function () {
            const submitButton = form.querySelector(
                'button[type="submit"], button:not([type])'
            );

            if (submitButton && form.checkValidity()) {
                submitButton.disabled = true;
                submitButton.style.opacity = "0.7";
                submitButton.textContent = "Please wait...";
            }
        });
    });

});
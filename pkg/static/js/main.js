function contactAdmin() {
        const propertyRef = '{{ property_item.ref }}';
        const propertyTitle = '{{ property_item.title }}';
        const message = encodeURIComponent(`Hello, I am interested in the ${propertyTitle}, with reference number: ${propertyRef}. Please send me more details.`);
        window.open(`https://wa.me/+2347069741483?text=${message}`, '_blank');
    }


  // Initialize GLightbox for the gallery
  document.addEventListener("DOMContentLoaded", function () {
    const lightbox = GLightbox({
      selector: '[data-gallery="property-gallery"]',
      loop: true,
      touchNavigation: true,
    });
  });

  document.querySelectorAll('.dropdown-hover').forEach(function (dropdown) {
    if (window.matchMedia('(min-width: 992px)').matches) {
      const toggle = dropdown.querySelector('[data-bs-toggle="dropdown"]');
      const menu = dropdown.querySelector('.dropdown-menu');
      const bsDropdown = bootstrap.Dropdown.getOrCreateInstance(toggle);

      dropdown.addEventListener('mouseenter', () => bsDropdown.show());
      dropdown.addEventListener('mouseleave', () => bsDropdown.hide());

      // Small fade-in feel
      dropdown.addEventListener('shown.bs.dropdown', () => menu.classList.add('showing'));
      dropdown.addEventListener('hide.bs.dropdown', () => menu.classList.remove('showing'));
    }
  });

  // login
    function togglePassword() {
        const passwordInput = document.getElementById('password');
        const toggleIcon = document.getElementById('toggle-icon');
        const type = passwordInput.getAttribute('type') === 'password' ? 'text' : 'password';
        passwordInput.setAttribute('type', type);
        toggleIcon.classList.toggle('fa-eye');
        toggleIcon.classList.toggle('fa-eye-slash');
    }
  

    // toast alert
    
  document.addEventListener("DOMContentLoaded", function () {
    const toastElList = [].slice.call(document.querySelectorAll('.toast'))
    toastElList.forEach(function (toastEl) {
      const toast = new bootstrap.Toast(toastEl, { delay: 4000 })
      toast.show()
    })
  })


  // Property Tabs with AJAX
document.addEventListener("DOMContentLoaded", function() {
  const tabs = document.querySelectorAll("#purposeTabs button");
  const propertyContainer = document.querySelector("#propertyContainer");

  function loadProperties(purpose="all", page=1) {
    fetch(`/api/properties?purpose=${purpose}&page=${page}`)
      .then(res => res.text())
      .then(html => {
        propertyContainer.innerHTML = html;

        // Re-bind pagination buttons
        document.querySelectorAll(".load-page").forEach(btn => {
          btn.addEventListener("click", function() {
            loadProperties(this.dataset.purpose, this.dataset.page);
          });
        });
      });
  }

  // Tab clicks
  tabs.forEach(tab => {
    tab.addEventListener("click", function() {
      tabs.forEach(t => t.classList.remove("active"));
      this.classList.add("active");
      loadProperties(this.dataset.purpose, 1);
    });
  });

  // ✅ Load "All" by default
  loadProperties("all", 1);
});

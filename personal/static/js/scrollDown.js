function activateNavigation() {
    const sections = document.querySelectorAll("section");
    const navContainer = document.createElement("scrollnav");
    const navItems = Array.from(sections).map(section => {
        return `
            <div class="scrollnav-item" data-for-section="${section.id}">
                <a href="#${section.id}" class="scrollnav-link"></a>
                <span class="scrollnav-label">${section.dataset.label}</span>
            </div>
        `;
    });
    if (document.querySelector('scrollnav') === null) {

        navContainer.classList.add("scrollnav");
    
        navContainer.innerHTML = navItems.join("");
        
        const observer = new IntersectionObserver(entries => {
            document.querySelectorAll(".scrollnav-link").forEach(navLink => {
                navLink.classList.remove("scrollnav-link-selected");
            });

            const visibleSection = entries.filter(entry => entry.isIntersecting)[0];
            
            document.querySelector(`.scrollnav-item[data-for-section="${visibleSection.target.id}"] .scrollnav-link`).classList.add("scrollnav-link-selected");

        }, { threshold: 0.5 });

        sections.forEach(section => observer.observe(section));

        document.body.appendChild(navContainer);
    };

}

// Fade out if scroll is at top, fade in if scrolling down
var lastScrollTop = 50;

window.addEventListener("scroll", function(){  
    var st = window.pageYOffset || document.documentElement.scrollTop;  
    if (st > lastScrollTop){
        document.getElementById("yourPrice").style.opacity = 1;
        document.getElementById("completeForm").style.opacity = 1;        
    } else if (st == 0) {
        document.getElementById("yourPrice").style.opacity = 0;
        document.getElementById("completeForm").style.opacity = 0;     
    }
    lastScrollTop = st;
}, false);


// Hides the form until home or business is clicked
$(document).ready(function() {
    // this is executed once when the page loads

    $('input[name=customer_type]:radio').change(function(e) {
        
        // fade when radio button is changed

        let value = e.target.value.trim()
        if (value != null) {
            activateNavigation();

            $('#yourPrice').fadeTo(100, 0);
            $('#completeForm').fadeTo(100, 0);

            $(".helperText").removeClass('d-none');

            $('#yourPrice').removeClass('d-none');
            $('#completeForm').removeClass('d-none');
            property_type(value);
        }
        
    });
    $('input[name=customer_type]:radio').each(function(e) {
        $(".helperText").addClass('d-none');
        
        $('#yourPrice').addClass('d-none');
        $('#completeForm').addClass('d-none');

    });

    // Set the hidden proposed price plan equal to radio button selected
    $('input[name=rate]:radio').change(function(e) {
        let value = e.target.value.trim()
        if (value != null) {

            var a = $('#id_proposed_plan option').filter(function () {return $(this).html() == value;}).val()
            $("#id_proposed_plan").val(a);

        }
        
    });

});
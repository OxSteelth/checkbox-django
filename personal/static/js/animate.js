$(document).on("scroll", function() {
    var pageTop = $(document).scrollTop();
    var pageBottom = pageTop + $(window).height();
    var tags = $(".tag");
  
    for (var i = 0; i < tags.length; i++) {
      var tag = tags[i];
  
      if ($(tag).position().top < pageBottom) {
        $(tag).addClass("visible");
      } else {
        $(tag).removeClass("visible");
      }
    }
  });
  

// Sign up form scrolling animation
var lastScrollTop = 50;

window.addEventListener("scroll", function(){  
    var st = window.pageYOffset || document.documentElement.scrollTop;  
    if (st > lastScrollTop){
        document.getElementById("scrollDown").style.opacity = 1;
    } else if (st == 0) {
      document.getElementById("scrollDown").style.opacity = 0;
    }
    lastScrollTop = st;
}, false);
  
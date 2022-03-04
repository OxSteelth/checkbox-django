$(document).on("scroll", function() {
    var pageTop = $(document).scrollTop();
    var pageBottom = pageTop + $(window).height();
    
    var fadeUp = $(".fade-up");
  
    for (var i = 0; i < fadeUp.length; i++) {
      var tag = fadeUp[i];
  
      if ($(tag).position().top < pageBottom) {
        $(tag).addClass("visible");
      } else {
        $(tag).removeClass("visible");
      }
    }

    var fadeDown = $(".fade-down");
  
    for (var i = 0; i < fadeDown.length; i++) {
      var tag = fadeDown[i];
  
      if ($(tag).position().top < pageBottom) {
        $(tag).addClass("visible");
      } else {
        $(tag).removeClass("visible");
      }
    }

    var fadeleft = $(".fade-left");
  
    for (var i = 0; i < fadeleft.length; i++) {
      var tag = fadeleft[i];
  
      if ($(tag).position().top < pageBottom) {
        $(tag).addClass("visible");
      } else {
        $(tag).removeClass("visible");
      }
    }

    var fadeRight = $(".fade-right");
  
    for (var i = 0; i < fadeRight.length; i++) {
      var tag = fadeRight[i];
  
      if ($(tag).position().top < pageBottom) {
        $(tag).addClass("visible");
      } else {
        $(tag).removeClass("visible");
      }
    }
  });
  
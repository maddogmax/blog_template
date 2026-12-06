(function () {
      try {
        var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        if (reduced) return;

        var bandImg = document.getElementById('band-parallax-img');
        var storyImg = document.getElementById('story-parallax-img');
        var ticking = false;

        function updateParallax() {
          ticking = false;
          var vh = window.innerHeight || 800;

          if (bandImg) {
            var bandRect = bandImg.parentElement.getBoundingClientRect();
            if (bandRect.bottom > 0 && bandRect.top < vh) {
              var progress = (vh - bandRect.top) / (vh + bandRect.height);
              var offset = (progress - 0.5) * -40;
              bandImg.style.transform = 'translateY(' + offset.toFixed(1) + 'px)';
            }
          }

          if (storyImg) {
            var storyRect = storyImg.parentElement.getBoundingClientRect();
            if (storyRect.bottom > 0 && storyRect.top < vh) {
              var sProgress = (vh - storyRect.top) / (vh + storyRect.height);
              var sOffset = (sProgress - 0.5) * -40;
              storyImg.style.transform = 'translateY(' + sOffset.toFixed(1) + 'px)';
            }
          }
        }

        window.addEventListener('scroll', function () {
          if (!ticking) {
            window.requestAnimationFrame(updateParallax);
            ticking = true;
          }
        }, { passive: true });
      } catch (e) {
        // Fallback: static images remain in place
      }
    })();

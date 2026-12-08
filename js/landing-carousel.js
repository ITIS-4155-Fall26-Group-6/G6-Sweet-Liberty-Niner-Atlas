const landingCarouselImages = [
    "images/landing-page/landing-background-1.avif",
    "images/landing-page/Campus-Beauty_FALL-Leaves_2502_2958_ah.jpg",
    "images/landing-page/FALL_23031_campus_10-21-2022_525_kpl.jpg",
    "images/landing-page/UNC-C_Photo-Collection_23022_campus_09-05-2017_img295.jpg",
    "images/landing-page/UNC-C_Photo-Collection_23025_Grigg Through Orbis.jpg"
];

const landingCarouselLayers = [
    document.getElementById("landing-image-a"),
    document.getElementById("landing-image-b")
];

const preloadLandingImage = (src) => new Promise((resolve) => {
    const image = new Image();
    image.onload = () => resolve(src);
    image.onerror = () => resolve(null);
    image.src = src;
});

const startLandingCarousel = async () => {
    const availableImages = (
        await Promise.all(landingCarouselImages.map(preloadLandingImage))
    ).filter(Boolean);

    if (!availableImages.length) {
        return;
    }

    let currentImage = 0;
    let activeLayer = 0;
    let rotationTimer;

    landingCarouselLayers[0].src = availableImages[0];
    landingCarouselLayers[1].src = availableImages[Math.min(1, availableImages.length - 1)];

    const scheduleNextImage = () => {
        if (availableImages.length < 2 || document.hidden) {
            return;
        }

        const delay = 3000 + Math.random() * 2000;
        rotationTimer = window.setTimeout(showNextImage, delay);
    };

    const showNextImage = () => {
        currentImage = (currentImage + 1) % availableImages.length;
        const nextLayer = activeLayer === 0 ? 1 : 0;

        landingCarouselLayers[nextLayer].src = availableImages[currentImage];
        landingCarouselLayers[nextLayer].classList.add("is-active");
        landingCarouselLayers[activeLayer].classList.remove("is-active");

        activeLayer = nextLayer;
        scheduleNextImage();
    };

    document.addEventListener("visibilitychange", () => {
        window.clearTimeout(rotationTimer);
        scheduleNextImage();
    });

    if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        scheduleNextImage();
    }
};

startLandingCarousel();

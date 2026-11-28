console.log("SafeBrowse Extension đã được kích hoạt thành công!");

const sampleBadWords = ["bóng đực", "Xàm lol", "ma túy", "See"]; 

function blurBadContent() {
    const elements = document.querySelectorAll("p, span, h1, h2, h3"); 
    
    elements.forEach(el => {
        sampleBadWords.forEach(word => {
            if (el.textContent.includes(word)) {
                el.style.filter = "blur(6px)"; 
                el.style.transition = "filter 0.3s ease";
            }
        });
    });
}

blurBadContent();
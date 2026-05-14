document.addEventListener("DOMContentLoaded", () => {
  const imageInput = document.querySelector(".image-input");
  const preview = document.querySelector("[data-upload-preview]");

  imageInput?.addEventListener("change", () => {
    const file = imageInput.files?.[0];
    if (!file || !preview) return;
    const imageUrl = URL.createObjectURL(file);
    preview.innerHTML = `<img src="${imageUrl}" alt="Selected property image preview">`;
  });
});

/** Size that fits the longest side within `max` px, keeping the aspect ratio. */
export function scaledSize(width: number, height: number, max = 1024): { width: number; height: number } {
  if (width <= 0 || height <= 0) throw new Error("bad image size");
  const longest = Math.max(width, height);
  if (longest <= max) return { width, height };
  const k = max / longest;
  return { width: Math.round(width * k), height: Math.round(height * k) };
}

/**
 * Shrinks a photo on the phone and re-encodes it as JPEG.
 * Drawing to a canvas drops EXIF (including GPS), so the original file never leaves the device.
 */
export async function compressPhoto(file: File, max = 1024, quality = 0.8): Promise<string> {
  const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  const { width, height } = scaledSize(bitmap.width, bitmap.height, max);
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas is not available");
  ctx.drawImage(bitmap, 0, 0, width, height);
  bitmap.close();
  return canvas.toDataURL("image/jpeg", quality);
}

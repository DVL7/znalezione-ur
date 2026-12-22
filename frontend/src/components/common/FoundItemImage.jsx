
function FoundItemImage({ user, imageUrl }) {
  if (user?.role !== 'admin') {
    return null;
  }

  return (
    <img
      src={imageUrl}
      alt="Found item"
      style={{
        maxWidth: '100%',
        height: 'auto',
        objectFit: 'contain'
      }}
    />
  );
}

export default FoundItemImage;

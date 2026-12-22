
function LostItemImage({ user, imageUrl }) {
  const allowedRoles = ['admin', 'staff'];

  if (!allowedRoles.includes(user?.role)) {
    return null;
  }

  return (
    <img
      src={imageUrl}
      alt="Lost item"
      style={{
        maxWidth: '100%',
        height: 'auto',
        objectFit: 'contain'
      }}
    />
  );
}

export default LostItemImage;

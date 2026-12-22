import { Link } from 'react-router-dom';
import { Button } from '@mui/material';
import { Container, Typography, Paper} from '@mui/material';
import { useThemeMode } from '../../theme/ThemeContext';


function HomePage() {
  const { mode, toggleTheme } = useThemeMode();

  return (
    <Container maxWidth="lg" sx={{ mt: 5 }}>
      <Typography variant="h3" gutterBottom>
        Lost & Found
      </Typography>

      <Typography variant="body1">
        Welcome to the Lost and Found System.
      </Typography>

      <Button
        component={Link}
        to="/login"
        variant="contained"
        sx={{ mt: 2 }}
      >
        Login
      </Button>

      <Button variant="outlined" onClick={toggleTheme}>
        Switch to {mode === 'light' ? 'Dark' : 'Light'} Mode
      </Button>

      <Paper sx={{ mt: 4, p: 3 }}>
        <Typography variant="h5">
          Browse found items
        </Typography>

        <Typography>
          Here you will find registered found items.
        </Typography>
      </Paper>
    </Container>
    
  );
  
}

export default HomePage;

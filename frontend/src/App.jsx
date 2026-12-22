
import { BrowserRouter, Routes, Route } from 'react-router-dom';

import ErrorPage from './components/ErrorPage';
import ApiErrorHandler from './components/ApiErrorHandler';
import Navbar from './components/Navbar';
import RequireAuth from './components/RequireAuth';
import RequireRole from './components/RequireRole';

import LoginPage from './pages/public/LoginPage';
import RegisterPage from './pages/public/RegisterPage';
import ForgotPasswordPage from './pages/public/ForgotPasswordPage';
import ResetPasswordPage from './pages/public/ResetPasswordPage';
import FoundItemsPage from './pages/public/FoundItemsPage';
import ItemDetailsPage from './pages/public/ItemDetailsPage';

import MyLostItemsPage from './pages/public/MyLostItemsPage';
import CreateLostItemPage from './pages/public/CreateLostItemPage';
import EditLostItemPage from './pages/user/EditLostItemPage';

function App() {
  return (
    <BrowserRouter>
      <Navbar />
      <ApiErrorHandler />

      <Routes>
        {/* Public routes */}
        <Route path="/" element={<FoundItemsPage />} />
        <Route path="/items/:id" element={<ItemDetailsPage />} />

        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        <Route path="/forgot" element={<ForgotPasswordPage />} />
        {/* Keep the old URL working too */}
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />

        <Route path="/reset" element={<ResetPasswordPage />} />

        {/* Authenticated routes */}
        <Route element={<RequireAuth />}>
          <Route
            path="/private-test"
            element={<h1>You are logged in!</h1>}
          />
        </Route>

        {/* for User */}
        <Route
          path="/me"
          element={<RequireRole allowedRoles={['user']} />}
        >
          <Route index element={<h1>My Account</h1>} />
          <Route path="lost-items" element={<MyLostItemsPage />} />
          <Route
            path="lost-items/create"
            element={<CreateLostItemPage />}
          />
          <Route
            path="lost-items/:id/edit"
            element={<EditLostItemPage />}
          />
        </Route>

        {/* for Staff  */}
        <Route
          path="/staff"
          element={<RequireRole allowedRoles={['staff', 'admin']} />}
        >
          <Route index element={<h1>Staff Dashboard</h1>} />
        </Route>

        {/* for Admin */}
        <Route
          path="/admin"
          element={<RequireRole allowedRoles={['admin']} />}
        >
          <Route index element={<h1>Admin Dashboard</h1>} />
        </Route>

        {/* for Error  */}
        <Route
          path="/401"
          element={
            <ErrorPage
              code="401"
              title="Authentication Required"
              message="Please log in to access this page."
            />
          }
        />

        <Route
          path="/403"
          element={
            <ErrorPage
              code="403"
              title="Access Forbidden"
              message="You do not have permission to access this resource."
            />
          }
        />

        <Route
          path="/404"
          element={
            <ErrorPage
              code="404"
              title="Page Not Found"
              message="The page you are looking for does not exist."
            />
          }
        />

        <Route
          path="/500"
          element={
            <ErrorPage
              code="500"
              title="Server Error"
              message="Something went wrong on the server. Please try again later."
            />
          }
        />

        {/* Unknown URLs */}
        <Route
          path="*"
          element={
            <ErrorPage
              code="404"
              title="Page Not Found"
              message="The page you are looking for does not exist."
            />
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;

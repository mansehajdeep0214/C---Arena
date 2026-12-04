import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { AdminRoute, ProtectedRoute } from './components/ProtectedRoute'
import AppLayout from './layouts/AppLayout'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import DashboardPage from './pages/DashboardPage'
import QuestionPoolPage from './pages/QuestionPoolPage'
import PracticeQuestionPage from './pages/PracticeQuestionPage'
import UploadQuestionPage from './pages/UploadQuestionPage'
import MyContributionsPage from './pages/MyContributionsPage'
import TestArenaPage from './pages/TestArenaPage'
import TestResultsPage from './pages/TestResultsPage'
import TestHistoryPage from './pages/TestHistoryPage'
import LeaderboardPage from './pages/LeaderboardPage'
import ProfilePage from './pages/ProfilePage'
import AdminModerationPage from './pages/AdminModerationPage'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route element={<ProtectedRoute />}>
            <Route element={<AppLayout />}>
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/pool" element={<QuestionPoolPage />} />
              <Route path="/pool/:id" element={<PracticeQuestionPage />} />
              <Route path="/contribute" element={<UploadQuestionPage />} />
              <Route path="/contribute/:id" element={<UploadQuestionPage />} />
              <Route path="/contributions" element={<MyContributionsPage />} />
              <Route path="/test" element={<TestArenaPage />} />
              <Route path="/test/:id" element={<TestArenaPage />} />
              <Route path="/tests/:id/results" element={<TestResultsPage />} />
              <Route path="/history" element={<TestHistoryPage />} />
              <Route path="/leaderboard" element={<LeaderboardPage />} />
              <Route path="/profile" element={<ProfilePage />} />

              <Route element={<AdminRoute />}>
                <Route path="/admin" element={<AdminModerationPage />} />
              </Route>
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

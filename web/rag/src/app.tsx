import { ThemeProvider } from '@gravity-ui/uikit'
import ChatPage from './pages/chat-page/chat-page'

export default function App() {
  return (
    <ThemeProvider theme="system">
      <ChatPage />
    </ThemeProvider>
  )
}

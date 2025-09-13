import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  SafeAreaView,
  ScrollView,
  TouchableOpacity,
  TextInput,
  Alert,
  Modal,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { router } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Notifications from 'expo-notifications';

interface Schedule {
  id: string;
  title: string;
  description: string;
  date: string;
  repeat_type: 'none' | 'daily' | 'weekly';
  is_completed: boolean;
  created_at: string;
}

// Configure notifications
Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowAlert: true,
    shouldPlaySound: false,
    shouldSetBadge: false,
  }),
});

export default function ScheduleScreen() {
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [showAddModal, setShowAddModal] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    date: new Date().toISOString().split('T')[0],
    time: '09:00',
    repeat_type: 'none' as 'none' | 'daily' | 'weekly',
  });
  const [loading, setLoading] = useState(true);
  const [permissionGranted, setPermissionGranted] = useState(false);

  const API_URL = process.env.EXPO_PUBLIC_BACKEND_URL || '';

  useEffect(() => {
    requestNotificationPermissions();
    loadSchedules();
  }, []);

  const requestNotificationPermissions = async () => {
    const { status } = await Notifications.requestPermissionsAsync();
    setPermissionGranted(status === 'granted');
    
    if (status !== 'granted') {
      Alert.alert(
        'Notification Permission',
        'Please enable notifications to receive schedule reminders'
      );
    }
  };

  const loadSchedules = async () => {
    try {
      const token = await AsyncStorage.getItem('authToken');
      if (!token) return;

      const response = await fetch(`${API_URL}/api/schedule`, {
        headers: { 'Authorization': `Bearer ${token}` },
      });
      
      if (response.ok) {
        const data = await response.json();
        setSchedules(data);
      }
    } catch (error) {
      console.error('Error loading schedules:', error);
    } finally {
      setLoading(false);
    }
  };

  const scheduleNotification = async (schedule: any) => {
    if (!permissionGranted) return;

    try {
      const scheduledDate = new Date(`${schedule.date}T${schedule.time}`);
      
      await Notifications.scheduleNotificationAsync({
        content: {
          title: schedule.title,
          body: schedule.description,
          sound: 'default',
        },
        trigger: {
          date: scheduledDate,
        },
      });
    } catch (error) {
      console.error('Error scheduling notification:', error);
    }
  };

  const addSchedule = async () => {
    if (!formData.title || !formData.description) {
      Alert.alert('Error', 'Please fill all fields');
      return;
    }

    try {
      const token = await AsyncStorage.getItem('authToken');
      if (!token) return;

      const scheduledDateTime = new Date(`${formData.date}T${formData.time}`);

      const response = await fetch(`${API_URL}/api/schedule`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          title: formData.title,
          description: formData.description,
          date: scheduledDateTime.toISOString(),
          repeat_type: formData.repeat_type,
        }),
      });

      if (response.ok) {
        // Schedule notification
        await scheduleNotification({
          ...formData,
          date: formData.date,
          time: formData.time,
        });

        setShowAddModal(false);
        setFormData({
          title: '',
          description: '',
          date: new Date().toISOString().split('T')[0],
          time: '09:00',
          repeat_type: 'none',
        });
        loadSchedules();
        Alert.alert('Success', 'Schedule added successfully');
      } else {
        Alert.alert('Error', 'Failed to add schedule');
      }
    } catch (error) {
      console.error('Error adding schedule:', error);
      Alert.alert('Error', 'Network error');
    }
  };

  const completeSchedule = async (scheduleId: string) => {
    try {
      const token = await AsyncStorage.getItem('authToken');
      if (!token) return;

      const response = await fetch(`${API_URL}/api/schedule/${scheduleId}/complete`, {
        method: 'PUT',
        headers: { 'Authorization': `Bearer ${token}` },
      });

      if (response.ok) {
        loadSchedules();
      }
    } catch (error) {
      console.error('Error completing schedule:', error);
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  const isToday = (dateString: string) => {
    const date = new Date(dateString);
    const today = new Date();
    return date.toDateString() === today.toDateString();
  };

  const isPast = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    return date < now;
  };

  const getTodaySchedules = () => {
    return schedules.filter(schedule => isToday(schedule.date) && !schedule.is_completed);
  };

  const getUpcomingSchedules = () => {
    return schedules.filter(schedule => !isToday(schedule.date) && !isPast(schedule.date));
  };

  const getCompletedSchedules = () => {
    return schedules.filter(schedule => schedule.is_completed);
  };

  if (loading) {
    return (
      <SafeAreaView style={styles.container}>
        <StatusBar style="light" />
        <View style={styles.loadingContainer}>
          <Text style={styles.loadingText}>Loading schedules...</Text>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar style="light" />
      
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()}>
          <Ionicons name="arrow-back" size={24} color="#fff" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Schedule Planner</Text>
        <TouchableOpacity onPress={loadSchedules}>
          <Ionicons name="refresh" size={24} color="#fff" />
        </TouchableOpacity>
      </View>

      <ScrollView style={styles.content} showsVerticalScrollIndicator={false}>
        {/* Today's Tasks */}
        <View style={styles.sectionCard}>
          <Text style={styles.sectionTitle}>Today's Tasks</Text>
          {getTodaySchedules().length === 0 ? (
            <Text style={styles.emptyText}>No tasks for today</Text>
          ) : (
            getTodaySchedules().map((schedule, index) => (
              <View key={index} style={styles.scheduleItem}>
                <TouchableOpacity
                  style={styles.checkButton}
                  onPress={() => completeSchedule(schedule.id)}
                >
                  <Ionicons name="checkmark" size={20} color="#fff" />
                </TouchableOpacity>
                <View style={styles.scheduleInfo}>
                  <Text style={styles.scheduleTitle}>{schedule.title}</Text>
                  <Text style={styles.scheduleDescription}>
                    {schedule.description}
                  </Text>
                  <Text style={styles.scheduleTime}>
                    {formatDate(schedule.date)}
                  </Text>
                </View>
                <View style={[
                  styles.repeatBadge,
                  { backgroundColor: schedule.repeat_type !== 'none' ? '#45B7D1' : '#666' }
                ]}>
                  <Text style={styles.repeatText}>
                    {schedule.repeat_type === 'daily' ? 'D' : 
                     schedule.repeat_type === 'weekly' ? 'W' : 'O'}
                  </Text>
                </View>
              </View>
            ))
          )}
        </View>

        {/* Upcoming Tasks */}
        <View style={styles.sectionCard}>
          <Text style={styles.sectionTitle}>Upcoming Tasks</Text>
          {getUpcomingSchedules().length === 0 ? (
            <Text style={styles.emptyText}>No upcoming tasks</Text>
          ) : (
            getUpcomingSchedules().slice(0, 10).map((schedule, index) => (
              <View key={index} style={styles.scheduleItem}>
                <View style={styles.upcomingIcon}>
                  <Ionicons name="time-outline" size={20} color="#45B7D1" />
                </View>
                <View style={styles.scheduleInfo}>
                  <Text style={styles.scheduleTitle}>{schedule.title}</Text>
                  <Text style={styles.scheduleDescription}>
                    {schedule.description}
                  </Text>
                  <Text style={styles.scheduleTime}>
                    {formatDate(schedule.date)}
                  </Text>
                </View>
                <View style={[
                  styles.repeatBadge,
                  { backgroundColor: schedule.repeat_type !== 'none' ? '#45B7D1' : '#666' }
                ]}>
                  <Text style={styles.repeatText}>
                    {schedule.repeat_type === 'daily' ? 'D' : 
                     schedule.repeat_type === 'weekly' ? 'W' : 'O'}
                  </Text>
                </View>
              </View>
            ))
          )}
        </View>

        {/* Completed Tasks */}
        {getCompletedSchedules().length > 0 && (
          <View style={styles.sectionCard}>
            <Text style={styles.sectionTitle}>Completed Tasks</Text>
            {getCompletedSchedules().slice(0, 5).map((schedule, index) => (
              <View key={index} style={[styles.scheduleItem, styles.completedItem]}>
                <View style={styles.completedIcon}>
                  <Ionicons name="checkmark-circle" size={20} color="#4ECDC4" />
                </View>
                <View style={styles.scheduleInfo}>
                  <Text style={[styles.scheduleTitle, styles.completedText]}>
                    {schedule.title}
                  </Text>
                  <Text style={[styles.scheduleDescription, styles.completedText]}>
                    {schedule.description}
                  </Text>
                  <Text style={[styles.scheduleTime, styles.completedText]}>
                    {formatDate(schedule.date)}
                  </Text>
                </View>
              </View>
            ))}
          </View>
        )}
      </ScrollView>

      <TouchableOpacity
        style={styles.addButton}
        onPress={() => setShowAddModal(true)}
      >
        <Ionicons name="add" size={24} color="#fff" />
      </TouchableOpacity>

      <Modal
        visible={showAddModal}
        animationType="slide"
        presentationStyle="pageSheet"
      >
        <SafeAreaView style={styles.modalContainer}>
          <KeyboardAvoidingView
            behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
            style={styles.modalContent}
          >
            <View style={styles.modalHeader}>
              <TouchableOpacity onPress={() => setShowAddModal(false)}>
                <Text style={styles.cancelButton}>Cancel</Text>
              </TouchableOpacity>
              <Text style={styles.modalTitle}>Add Schedule</Text>
              <TouchableOpacity onPress={addSchedule}>
                <Text style={styles.saveButton}>Save</Text>
              </TouchableOpacity>
            </View>

            <ScrollView style={styles.formContainer}>
              <View style={styles.inputGroup}>
                <Text style={styles.inputLabel}>Title</Text>
                <TextInput
                  style={styles.input}
                  value={formData.title}
                  onChangeText={(text) => setFormData({ ...formData, title: text })}
                  placeholder="Task title"
                  placeholderTextColor="#666"
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.inputLabel}>Description</Text>
                <TextInput
                  style={[styles.input, styles.textArea]}
                  value={formData.description}
                  onChangeText={(text) => setFormData({ ...formData, description: text })}
                  placeholder="Task description"
                  placeholderTextColor="#666"
                  multiline
                  numberOfLines={3}
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.inputLabel}>Date</Text>
                <TextInput
                  style={styles.input}
                  value={formData.date}
                  onChangeText={(text) => setFormData({ ...formData, date: text })}
                  placeholder="YYYY-MM-DD"
                  placeholderTextColor="#666"
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.inputLabel}>Time</Text>
                <TextInput
                  style={styles.input}
                  value={formData.time}
                  onChangeText={(text) => setFormData({ ...formData, time: text })}
                  placeholder="HH:MM"
                  placeholderTextColor="#666"
                />
              </View>

              <View style={styles.inputGroup}>
                <Text style={styles.inputLabel}>Repeat</Text>
                <View style={styles.repeatSelector}>
                  {['none', 'daily', 'weekly'].map(type => (
                    <TouchableOpacity
                      key={type}
                      style={[
                        styles.repeatButton,
                        formData.repeat_type === type && styles.activeRepeatButton
                      ]}
                      onPress={() => setFormData({ ...formData, repeat_type: type as any })}
                    >
                      <Text style={[
                        styles.repeatButtonText,
                        formData.repeat_type === type && styles.activeRepeatButtonText
                      ]}>
                        {type.charAt(0).toUpperCase() + type.slice(1)}
                      </Text>
                    </TouchableOpacity>
                  ))}
                </View>
              </View>
            </ScrollView>
          </KeyboardAvoidingView>
        </SafeAreaView>
      </Modal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 24,
    paddingVertical: 16,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#fff',
  },
  content: {
    flex: 1,
    paddingHorizontal: 24,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    color: '#fff',
    fontSize: 16,
  },
  sectionCard: {
    backgroundColor: '#1a1a1a',
    borderRadius: 16,
    padding: 20,
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#fff',
    marginBottom: 16,
  },
  emptyText: {
    color: '#666',
    textAlign: 'center',
    fontStyle: 'italic',
  },
  scheduleItem: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#333',
  },
  completedItem: {
    opacity: 0.6,
  },
  checkButton: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#4ECDC4',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  upcomingIcon: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#2a2a2a',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  completedIcon: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: 'transparent',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  scheduleInfo: {
    flex: 1,
  },
  scheduleTitle: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
    marginBottom: 4,
  },
  scheduleDescription: {
    color: '#888',
    fontSize: 14,
    marginBottom: 4,
  },
  scheduleTime: {
    color: '#666',
    fontSize: 12,
  },
  completedText: {
    textDecorationLine: 'line-through',
  },
  repeatBadge: {
    width: 24,
    height: 24,
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
  },
  repeatText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: 'bold',
  },
  addButton: {
    position: 'absolute',
    bottom: 24,
    right: 24,
    width: 56,
    height: 56,
    backgroundColor: '#007AFF',
    borderRadius: 28,
    justifyContent: 'center',
    alignItems: 'center',
    elevation: 8,
    shadowColor: '#007AFF',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
  },
  modalContainer: {
    flex: 1,
    backgroundColor: '#000',
  },
  modalContent: {
    flex: 1,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 24,
    paddingVertical: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#333',
  },
  modalTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#fff',
  },
  cancelButton: {
    fontSize: 16,
    color: '#FF6B6B',
  },
  saveButton: {
    fontSize: 16,
    color: '#007AFF',
    fontWeight: '600',
  },
  formContainer: {
    flex: 1,
    padding: 24,
  },
  inputGroup: {
    marginBottom: 20,
  },
  inputLabel: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
    marginBottom: 8,
  },
  input: {
    backgroundColor: '#1a1a1a',
    borderRadius: 12,
    paddingHorizontal: 16,
    paddingVertical: 16,
    fontSize: 16,
    color: '#fff',
    borderWidth: 1,
    borderColor: '#333',
  },
  textArea: {
    height: 80,
    textAlignVertical: 'top',
  },
  repeatSelector: {
    flexDirection: 'row',
    backgroundColor: '#1a1a1a',
    borderRadius: 12,
    padding: 4,
  },
  repeatButton: {
    flex: 1,
    paddingVertical: 12,
    alignItems: 'center',
    borderRadius: 8,
  },
  activeRepeatButton: {
    backgroundColor: '#007AFF',
  },
  repeatButtonText: {
    color: '#888',
    fontWeight: '600',
  },
  activeRepeatButtonText: {
    color: '#fff',
  },
});
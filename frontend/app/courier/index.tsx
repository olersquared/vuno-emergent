import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  RefreshControl,
  Alert,
  Switch,
} from 'react-native';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import axios from 'axios';
import Constants from 'expo-constants';
import { useAuth } from '../../lib/auth';

const API_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

export default function CourierHome() {
  const router = useRouter();
  const { user, logout, token } = useAuth();
  const [online, setOnline] = useState(false);
  const [stats, setStats] = useState<any>(null);
  const [availableOrders, setAvailableOrders] = useState<any[]>([]);
  const [earnings, setEarnings] = useState<any>(null);
  const [refreshing, setRefreshing] = useState(false);

  const fetchData = async () => {
    try {
      const [statsRes, ordersRes, earningsRes] = await Promise.all([
        axios.get(`${API_URL}/api/courier/stats`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        axios.get(`${API_URL}/api/courier/available-orders?limit=5`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        axios.get(`${API_URL}/api/courier/earnings?period=today`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);

      setStats(statsRes.data);
      setAvailableOrders(ordersRes.data);
      setEarnings(earningsRes.data);
      setOnline(statsRes.data.profile?.status === 'available');
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleToggleOnline = async (value: boolean) => {
    try {
      await axios.put(
        `${API_URL}/api/courier/status`,
        {
          status: value ? 'available' : 'offline',
          location: { lat: 9.0820, lng: 8.6753 }, // Mock location
        },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      setOnline(value);
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to update status');
    }
  };

  const handleAcceptOrder = async (orderId: string) => {
    try {
      await axios.post(
        `${API_URL}/api/courier/orders/${orderId}/accept`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      Alert.alert('Success', 'Order accepted!');
      fetchData();
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to accept order');
    }
  };

  const handleLogout = async () => {
    await logout();
    router.replace('/auth/welcome');
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <View>
          <Text style={styles.greeting}>Hello, {user?.full_name}!</Text>
          <Text style={styles.role}>Courier Dashboard</Text>
        </View>
        <TouchableOpacity onPress={handleLogout} style={styles.logoutButton}>
          <Ionicons name="log-out-outline" size={24} color="#EF4444" />
        </TouchableOpacity>
      </View>

      <ScrollView
        style={styles.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); fetchData(); }} />}
      >
        <View style={styles.statusCard}>
          <View style={styles.statusHeader}>
            <View>
              <Text style={styles.statusLabel}>Current Status</Text>
              <View style={styles.statusBadge}>
                <View style={[styles.statusDot, { backgroundColor: online ? '#10B981' : '#9CA3AF' }]} />
                <Text style={styles.statusText}>{online ? 'Online' : 'Offline'}</Text>
              </View>
            </View>
            <Switch
              value={online}
              onValueChange={handleToggleOnline}
              trackColor={{ false: '#D1D5DB', true: '#10B981' }}
              thumbColor="#FFFFFF"
            />
          </View>
          {!online && (
            <Text style={styles.statusHint}>Go online to start receiving orders</Text>
          )}
        </View>

        <View style={styles.statsContainer}>
          <View style={styles.statCard}>
            <Ionicons name="bicycle" size={24} color="#10B981" />
            <Text style={styles.statValue}>{stats?.active_order ? 1 : 0}</Text>
            <Text style={styles.statLabel}>Active</Text>
          </View>
          <View style={styles.statCard}>
            <Ionicons name="checkmark-circle" size={24} color="#4F46E5" />
            <Text style={styles.statValue}>{stats?.today_deliveries || 0}</Text>
            <Text style={styles.statLabel}>Today</Text>
          </View>
          <View style={styles.statCard}>
            <Ionicons name="cash" size={24} color="#F59E0B" />
            <Text style={styles.statValue}>₦{earnings?.earnings || 0}</Text>
            <Text style={styles.statLabel}>Earned</Text>
          </View>
        </View>

        {stats?.active_order && (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Active Delivery</Text>
            <TouchableOpacity
              style={styles.activeOrderCard}
              onPress={() => router.push(`/courier/order/${stats.active_order.id}`)}
            >
              <View style={styles.activeOrderHeader}>
                <Text style={styles.activeOrderNumber}>{stats.active_order.order_number}</Text>
                <View style={[styles.statusPill, { backgroundColor: '#10B98115' }]}>
                  <Text style={[styles.statusPillText, { color: '#10B981' }]}>
                    {stats.active_order.status}
                  </Text>
                </View>
              </View>
              <View style={styles.locationRow}>
                <Ionicons name="location" size={16} color="#10B981" />
                <Text style={styles.locationText} numberOfLines={1}>
                  {stats.active_order.pickup.address}
                </Text>
              </View>
              <View style={styles.locationRow}>
                <Ionicons name="location" size={16} color="#EF4444" />
                <Text style={styles.locationText} numberOfLines={1}>
                  {stats.active_order.dropoff.address}
                </Text>
              </View>
            </TouchableOpacity>
          </View>
        )}

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Available Orders</Text>
          {availableOrders.length === 0 ? (
            <View style={styles.emptyState}>
              <Ionicons name="bicycle-outline" size={48} color="#D1D5DB" />
              <Text style={styles.emptyText}>No orders available</Text>
              <Text style={styles.emptySubtext}>
                {online ? 'New orders will appear here' : 'Go online to see orders'}
              </Text>
            </View>
          ) : (
            availableOrders.map((order) => (
              <View key={order.id} style={styles.orderCard}>
                <View style={styles.orderHeader}>
                  <Text style={styles.orderNumber}>{order.order_number}</Text>
                  <Text style={styles.orderPrice}>₦{order.quote?.total_price}</Text>
                </View>
                <View style={styles.locationRow}>
                  <Ionicons name="location" size={14} color="#10B981" />
                  <Text style={styles.orderLocation} numberOfLines={1}>
                    {order.pickup.address}
                  </Text>
                </View>
                <View style={styles.locationRow}>
                  <Ionicons name="location" size={14} color="#EF4444" />
                  <Text style={styles.orderLocation} numberOfLines={1}>
                    {order.dropoff.address}
                  </Text>
                </View>
                <TouchableOpacity
                  style={styles.acceptButton}
                  onPress={() => handleAcceptOrder(order.id)}
                >
                  <Text style={styles.acceptButtonText}>Accept Order</Text>
                </TouchableOpacity>
              </View>
            ))
          )}
        </View>

        <View style={styles.performanceCard}>
          <Text style={styles.performanceTitle}>Performance</Text>
          <View style={styles.performanceRow}>
            <Text style={styles.performanceLabel}>Total Deliveries</Text>
            <Text style={styles.performanceValue}>
              {stats?.profile?.total_deliveries || 0}
            </Text>
          </View>
          <View style={styles.performanceRow}>
            <Text style={styles.performanceLabel}>Rating</Text>
            <View style={styles.ratingContainer}>
              <Ionicons name="star" size={16} color="#F59E0B" />
              <Text style={styles.performanceValue}>
                {stats?.profile?.rating?.toFixed(1) || '0.0'}
              </Text>
            </View>
          </View>
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F9FAFB',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 60,
    paddingHorizontal: 24,
    paddingBottom: 24,
    backgroundColor: '#FFFFFF',
  },
  greeting: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#111827',
  },
  role: {
    fontSize: 14,
    color: '#10B981',
    marginTop: 4,
  },
  logoutButton: {
    padding: 8,
  },
  content: {
    flex: 1,
  },
  statusCard: {
    margin: 16,
    padding: 20,
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
  },
  statusHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  statusLabel: {
    fontSize: 14,
    color: '#6B7280',
    marginBottom: 8,
  },
  statusBadge: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  statusDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
    marginRight: 8,
  },
  statusText: {
    fontSize: 18,
    fontWeight: '600',
    color: '#111827',
  },
  statusHint: {
    fontSize: 14,
    color: '#6B7280',
    marginTop: 12,
  },
  statsContainer: {
    flexDirection: 'row',
    paddingHorizontal: 16,
    marginBottom: 16,
  },
  statCard: {
    flex: 1,
    backgroundColor: '#FFFFFF',
    padding: 16,
    borderRadius: 12,
    alignItems: 'center',
    marginHorizontal: 4,
  },
  statValue: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#111827',
    marginTop: 8,
  },
  statLabel: {
    fontSize: 12,
    color: '#6B7280',
    marginTop: 4,
  },
  section: {
    paddingHorizontal: 16,
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#111827',
    marginBottom: 12,
  },
  activeOrderCard: {
    backgroundColor: '#FFFFFF',
    padding: 16,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#10B981',
  },
  activeOrderHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  activeOrderNumber: {
    fontSize: 16,
    fontWeight: '600',
    color: '#111827',
  },
  statusPill: {
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
  },
  statusPillText: {
    fontSize: 12,
    fontWeight: '600',
    textTransform: 'capitalize',
  },
  locationRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  locationText: {
    flex: 1,
    fontSize: 14,
    color: '#374151',
    marginLeft: 8,
  },
  orderCard: {
    backgroundColor: '#FFFFFF',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  orderHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  orderNumber: {
    fontSize: 14,
    fontWeight: '600',
    color: '#111827',
  },
  orderPrice: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#4F46E5',
  },
  orderLocation: {
    flex: 1,
    fontSize: 13,
    color: '#6B7280',
    marginLeft: 8,
  },
  acceptButton: {
    backgroundColor: '#10B981',
    paddingVertical: 12,
    borderRadius: 8,
    alignItems: 'center',
    marginTop: 12,
  },
  acceptButtonText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: '600',
  },
  emptyState: {
    alignItems: 'center',
    paddingVertical: 48,
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
  },
  emptyText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#6B7280',
    marginTop: 16,
  },
  emptySubtext: {
    fontSize: 14,
    color: '#9CA3AF',
    marginTop: 4,
  },
  performanceCard: {
    margin: 16,
    marginTop: 0,
    padding: 20,
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
  },
  performanceTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#111827',
    marginBottom: 16,
  },
  performanceRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  performanceLabel: {
    fontSize: 14,
    color: '#6B7280',
  },
  performanceValue: {
    fontSize: 16,
    fontWeight: '600',
    color: '#111827',
  },
  ratingContainer: {
    flexDirection: 'row',
    alignItems: 'center',
  },
});
